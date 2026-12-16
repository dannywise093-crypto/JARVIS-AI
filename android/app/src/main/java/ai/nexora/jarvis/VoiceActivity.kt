package ai.nexora.jarvis

import android.Manifest
import android.app.Activity
import android.content.pm.PackageManager
import android.media.MediaPlayer
import android.media.MediaRecorder
import android.os.Bundle
import android.widget.Button
import android.widget.EditText
import android.widget.LinearLayout
import android.widget.TextView
import java.io.File

/** Native Android clip-based voice runtime. Audio is sent only to the configured HTTPS JARVIS API. */
class VoiceActivity : Activity() {
    private lateinit var server: EditText
    private lateinit var device: EditText
    private lateinit var token: EditText
    private lateinit var status: TextView
    private var sessionId: String? = null
    private var recorder: MediaRecorder? = null
    private var recording: File? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(24, 32, 24, 24)
        }
        status = TextView(this).apply { text = "JARVIS voice runtime · microphone inactive" }
        server = field("HTTPS JARVIS API", "https://jarvis-ai-core-hko1.onrender.com")
        device = field("Paired device ID", "")
        token = field("Paired device token", "").apply {
            inputType = android.text.InputType.TYPE_CLASS_TEXT or android.text.InputType.TYPE_TEXT_VARIATION_PASSWORD
        }
        page.addView(status)
        page.addView(server)
        page.addView(device)
        page.addView(token)
        page.addView(button("Connect voice session") { connect() })
        page.addView(button("Start microphone") { startRecording() })
        page.addView(button("Stop microphone") { stopRecording() })
        page.addView(button("Send voice and play reply") { sendTurn() })
        page.addView(button("Close session") { closeSession() })
        setContentView(page)
    }

    private fun field(hintText: String, value: String) = EditText(this).apply {
        hint = hintText
        setText(value)
        singleLine = true
    }

    private fun button(title: String, action: () -> Unit) = Button(this).apply {
        text = title
        setOnClickListener { action() }
    }

    private fun client() = VoiceApiClient(
        server.text.toString(), device.text.toString(), token.text.toString()
    )

    private fun connect() {
        status.text = "Connecting to JARVIS…"
        Thread {
            try {
                val newSession = client().startSession()
                sessionId = newSession
                runOnUiThread { status.text = "Session connected · microphone inactive" }
            } catch (e: Exception) {
                runOnUiThread { status.text = e.message ?: "Connection failed" }
            }
        }.start()
    }

    private fun startRecording() {
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 704)
            return
        }
        if (sessionId == null) {
            status.text = "Connect an authenticated paired device first."
            return
        }
        try {
            val output = File(cacheDir, "jarvis-input.3gp")
            val active = MediaRecorder()
            active.setAudioSource(MediaRecorder.AudioSource.MIC)
            active.setOutputFormat(MediaRecorder.OutputFormat.THREE_GPP)
            active.setAudioEncoder(MediaRecorder.AudioEncoder.AMR_NB)
            active.setOutputFile(output.absolutePath)
            active.prepare()
            active.start()
            recorder = active
            recording = output
            status.text = "MICROPHONE ACTIVE · recording"
        } catch (e: Exception) {
            recorder?.release()
            recorder = null
            status.text = e.message ?: "Microphone could not start"
        }
    }

    private fun stopRecording() {
        val active = recorder ?: return
        try {
            active.stop()
            status.text = "Recording ready to send"
        } catch (_: Exception) {
            recording?.delete()
            recording = null
            status.text = "Recording too short · try again"
        } finally {
            active.release()
            recorder = null
        }
    }

    private fun sendTurn() {
        val currentSession = sessionId ?: run { status.text = "Connect first"; return }
        val file = recording ?: run { status.text = "Record a voice instruction first"; return }
        status.text = "Sending audio to JARVIS…"
        Thread {
            try {
                val reply = client().sendAudio(currentSession, file)
                val output = File(cacheDir, "jarvis-reply.mp3")
                output.writeBytes(reply)
                file.delete()
                recording = null
                runOnUiThread {
                    status.text = "JARVIS response received · playing"
                    MediaPlayer().apply {
                        setDataSource(output.absolutePath)
                        setOnCompletionListener { it.release(); output.delete() }
                        setOnErrorListener { player, _, _ -> player.release(); true }
                        prepare()
                        start()
                    }
                }
            } catch (e: Exception) {
                runOnUiThread { status.text = e.message ?: "Voice request failed" }
            }
        }.start()
    }

    private fun closeSession() {
        val currentSession = sessionId ?: return
        Thread {
            try {
                client().closeSession(currentSession)
                sessionId = null
                runOnUiThread { status.text = "Voice session closed" }
            } catch (e: Exception) {
                runOnUiThread { status.text = e.message ?: "Could not close session" }
            }
        }.start()
    }

    override fun onRequestPermissionsResult(requestCode: Int, permissions: Array<out String>, grantResults: IntArray) {
        super.onRequestPermissionsResult(requestCode, permissions, grantResults)
        if (requestCode == 704) {
            status.text = if (grantResults.firstOrNull() == PackageManager.PERMISSION_GRANTED) {
                "Microphone permission granted · tap Start microphone"
            } else {
                "Microphone permission denied"
            }
        }
    }

    override fun onStop() {
        super.onStop()
        recorder?.let {
            try { it.stop() } catch (_: Exception) {}
            it.release()
        }
        recorder = null
    }
}
