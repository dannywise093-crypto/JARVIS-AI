package ai.nexora.jarvis

import android.app.Activity
import android.os.Bundle
import android.view.Gravity
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : Activity() {
    private lateinit var status: TextView

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        val layout = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setPadding(32, 48, 32, 48)
        }
        val title = TextView(this).apply {
            text = "JARVIS"
            textSize = 32f
            gravity = Gravity.CENTER
        }
        val subtitle = TextView(this).apply {
            text = "Android Companion · Local connection"
            textSize = 16f
            gravity = Gravity.CENTER
        }
        status = TextView(this).apply {
            text = "Not connected"
            textSize = 16f
            gravity = Gravity.CENTER
            setPadding(0, 32, 0, 24)
        }
        val checkButton = Button(this).apply {
            text = "Check JARVIS connection"
            setOnClickListener { checkLocalServer() }
        }

        layout.addView(title)
        layout.addView(subtitle)
        layout.addView(status)
        layout.addView(checkButton)
        setContentView(layout)
    }

    private fun checkLocalServer() {
        status.text = "Checking local JARVIS service…"
        Thread {
            val message = try {
                val connection = (URL("http://127.0.0.1:8000/health").openConnection() as HttpURLConnection)
                connection.connectTimeout = 2500
                connection.readTimeout = 2500
                connection.requestMethod = "GET"
                val body = connection.inputStream.bufferedReader().use { it.readText() }
                connection.disconnect()
                "JARVIS service responded: $body"
            } catch (_: Exception) {
                "No local JARVIS service found. Start the Python API on this phone first."
            }
            runOnUiThread { status.text = message }
        }.start()
    }
}
