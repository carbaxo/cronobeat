package com.cronobeat.app

import android.os.Bundle
import android.view.WindowManager
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.viewModels
import com.cronobeat.app.ui.App
import com.cronobeat.app.ui.CronobeatTheme
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.mlkit.vision.codescanner.GmsBarcodeScannerOptions
import com.google.mlkit.vision.codescanner.GmsBarcodeScanning

class MainActivity : ComponentActivity() {

    private val vm: JuegoViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        // Durante la partida el móvil está en la mesa: que no se apague la pantalla.
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        setContent {
            CronobeatTheme {
                App(vm = vm, escanear = ::escanear)
            }
        }
    }

    private fun escanear() {
        val opciones = GmsBarcodeScannerOptions.Builder()
            .setBarcodeFormats(Barcode.FORMAT_QR_CODE)
            .build()
        GmsBarcodeScanning.getClient(this, opciones)
            .startScan()
            .addOnSuccessListener { codigo -> vm.alEscanear(codigo.rawValue) }
            .addOnFailureListener {
                vm.mostrarError(
                    "No se pudo abrir el escáner. Si acabas de instalar la app, " +
                        "espera unos segundos a que Google Play descargue el módulo del escáner."
                )
            }
    }
}
