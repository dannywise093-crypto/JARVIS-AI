package ai.nexora.jarvis

import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.UUID

/** Authenticated client for the JARVIS bounded-clip voice API. */
class VoiceApiClient(
    private val baseUrl: String,
    private val deviceId: String,
    private val deviceToken: String
) {
    private val root = baseUrl.trim().trimEnd('/')

    init {
        require(root.startsWith("https://")) {
            "Use an HTTPS JARVIS server URL. Plain HTTP is not permitted."
        }
        require(deviceId.length in 3..128) { "Enter a valid paired device ID." }
        require(deviceToken.isNotBlank()) { "Enter the paired-device token." }
    }

    fun startSession(): String {
        val connection = open("/voice/sessions", "POST")
        return try {
            connection.doOutput = true
            connection.setRequestProperty("Content-Type", "application/json")
            connection.outputStream.use {
                it.write(JSONObject().put("device_id", deviceId).toString().toByteArray(Charsets.UTF_8))
            }
            val body = readResponse(connection)
            JSONObject(body).getString("session_id")
        } finally {
            connection.disconnect()
        }
    }

    fun sendAudio(sessionId: String, audioFile: File): ByteArray {
        require(audioFile.isFile && audioFile.length() in 1..(8L * 1024L * 1024L)) {
            "Recording is empty or exceeds the 8 MiB limit."
        }
        val boundary = "JARVIS-" + UUID.randomUUID().toString().replace("-", "")
        val connection = open("/voice/turns/$sessionId", "POST")
        return try {
            connection.doOutput = true
            connection.setRequestProperty("Content-Type", "multipart/form-data; boundary=$boundary")
            connection.outputStream.use { output ->
                output.write("--$boundary\r\n".toByteArray())
                output.write("Content-Disposition: form-data; name=\"audio\"; filename=\"voice.3gp\"\r\n".toByteArray())
                output.write("Content-Type: audio/3gpp\r\n\r\n".toByteArray())
                audioFile.inputStream().use { input -> input.copyTo(output) }
                output.write("\r\n--$boundary--\r\n".toByteArray())
            }
            val code = connection.responseCode
            if (code !in 200..299) {
                val message = connection.errorStream?.bufferedReader()?.use { it.readText() }.orEmpty()
                throw IllegalStateException("JARVIS voice request failed (HTTP $code): $message")
            }
            connection.inputStream.use { it.readBytes() }
        } finally {
            connection.disconnect()
        }
    }

    fun closeSession(sessionId: String) {
        val connection = open("/voice/sessions/$sessionId", "DELETE")
        try {
            readResponse(connection)
        } finally {
            connection.disconnect()
        }
    }

    private fun open(path: String, method: String): HttpURLConnection {
        val connection = URL(root + path).openConnection() as HttpURLConnection
        connection.requestMethod = method
        connection.connectTimeout = 10_000
        connection.readTimeout = 60_000
        connection.setRequestProperty("X-JARVIS-Device-Token", deviceToken)
        connection.setRequestProperty("Accept", "application/json, audio/mpeg")
        connection.setRequestProperty("Cache-Control", "no-store")
        return connection
    }

    private fun readResponse(connection: HttpURLConnection): String {
        val code = connection.responseCode
        val stream = if (code in 200..299) connection.inputStream else connection.errorStream
        val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
        if (code !in 200..299) {
            throw IllegalStateException("JARVIS request failed (HTTP $code): $body")
        }
        return body
    }
}
