package ai.nexora.jarvis

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.os.Bundle
import android.view.Gravity
import android.view.View
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import java.net.HttpURLConnection
import java.net.URL

class MainActivity : Activity() {
    private lateinit var runtimeStatus: TextView
    private lateinit var awarenessStatus: TextView

    private val background = Color.rgb(5, 13, 24)
    private val panel = Color.rgb(12, 28, 45)
    private val cyan = Color.rgb(63, 210, 235)
    private val muted = Color.rgb(145, 169, 190)
    private val white = Color.rgb(230, 245, 255)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = background
        window.navigationBarColor = background
        window.decorView.systemUiVisibility = 0

        val page = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(22, 28, 22, 28)
            setBackgroundColor(background)
        }

        val scroll = ScrollView(this).apply {
            isFillViewport = true
            addView(page)
        }

        page.addView(label("J.A.R.V.I.S", 30f, cyan, true))
        page.addView(label("PERSONAL SYSTEM INTERFACE", 11f, muted, true).apply {
            letterSpacing = 0.18f
            setPadding(0, 5, 0, 26)
        })

        val coreCard = card()
        coreCard.addView(label("CORE RUNTIME", 12f, muted, true))
        runtimeStatus = label("NOT CONNECTED", 19f, cyan, true).apply {
            setPadding(0, 12, 0, 4)
        }
        coreCard.addView(runtimeStatus)
        coreCard.addView(label("The interface is ready. The managed JARVIS runtime is not yet installed on this device.", 13f, white, false))
        page.addView(coreCard, spaced())

        val awarenessCard = card()
        awarenessCard.addView(label("SYSTEM AWARENESS", 12f, muted, true))
        awarenessStatus = label("Awaiting runtime connection", 14f, white, false).apply {
            setPadding(0, 12, 0, 0)
        }
        awarenessCard.addView(awarenessStatus)
        page.addView(awarenessCard, spaced())

        val deviceCard = card()
        deviceCard.addView(label("CONNECTED SYSTEMS", 12f, muted, true))
        deviceCard.addView(label("No paired devices reported", 15f, white, false).apply {
            setPadding(0, 12, 0, 0)
        })
        page.addView(deviceCard, spaced())

        val taskCard = card()
        taskCard.addView(label("TASK ORCHESTRATION", 12f, muted, true))
        taskCard.addView(label("Multi-device planning foundation available in the core. Execution remains approval-gated and requires installed platform adapters.", 13f, white, false).apply {
            setPadding(0, 12, 0, 0)
        })
        page.addView(taskCard, spaced())

        val connect = Button(this).apply {
            text = "CHECK RUNTIME CONNECTION"
            setTextColor(background)
            setBackgroundColor(cyan)
            setOnClickListener { checkRuntime() }
        }
        page.addView(connect, spaced())
        page.addView(Button(this).apply {
            text = "OPEN JARVIS VOICE RUNTIME"
            setTextColor(background)
            setBackgroundColor(cyan)
            setOnClickListener { startActivity(Intent(this@MainActivity, VoiceActivity::class.java)) }
        }, spaced())

        page.addView(label("VOICE CONTROL · DEVICE ADAPTERS · BACKGROUND RUNTIME", 10f, muted, true).apply {
            gravity = Gravity.CENTER
            setPadding(0, 24, 0, 0)
        })
        page.addView(label("These capabilities will appear when implemented and permissioned. This screen does not simulate them.", 11f, muted, false).apply {
            gravity = Gravity.CENTER
            setPadding(0, 8, 0, 16)
        })

        setContentView(scroll)
    }

    private fun card(): LinearLayout = LinearLayout(this).apply {
        orientation = LinearLayout.VERTICAL
        setPadding(18, 18, 18, 18)
        background = GradientDrawable().apply {
            setColor(panel)
            cornerRadius = 18f
            setStroke(1, Color.rgb(28, 65, 88))
        }
    }

    private fun label(textValue: String, size: Float, color: Int, bold: Boolean): TextView =
        TextView(this).apply {
            text = textValue
            textSize = size
            setTextColor(color)
            typeface = if (bold) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
        }

    private fun spaced() = LinearLayout.LayoutParams(
        LinearLayout.LayoutParams.MATCH_PARENT,
        LinearLayout.LayoutParams.WRAP_CONTENT
    ).apply { bottomMargin = 14 }

    private fun checkRuntime() {
        runtimeStatus.text = "CHECKING LOCAL RUNTIME…"
        awarenessStatus.text = "Requesting system awareness"
        Thread {
            var health = "Runtime unavailable"
            var awareness = "No awareness data received"
            try {
                health = getLocalEndpoint("/health")
                awareness = getLocalEndpoint("/system/awareness")
            } catch (_: Exception) {
                // Keep the UI honest; no background service is installed yet.
            }
            val finalHealth = health
            val finalAwareness = awareness
            runOnUiThread {
                runtimeStatus.text = if (finalHealth.startsWith("OK:")) "RUNTIME ONLINE" else "RUNTIME UNAVAILABLE"
                awarenessStatus.text = if (finalAwareness.startsWith("OK:")) {
                    "Awareness received from JARVIS core"
                } else {
                    "No local JARVIS runtime detected. The managed runtime milestone is still in development."
                }
            }
        }.start()
    }

    private fun getLocalEndpoint(path: String): String {
        val connection = URL("http://127.0.0.1:8000$path").openConnection() as HttpURLConnection
        connection.connectTimeout = 1800
        connection.readTimeout = 1800
        connection.requestMethod = "GET"
        return try {
            val code = connection.responseCode
            val stream = if (code in 200..299) connection.inputStream else connection.errorStream
            val body = stream?.bufferedReader()?.use { it.readText() }.orEmpty()
            if (code in 200..299) "OK:$body" else "HTTP $code"
        } finally {
            connection.disconnect()
        }
    }
}
