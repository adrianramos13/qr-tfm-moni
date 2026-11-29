"""Genera el QR (negro sobre blanco) que apunta a la web. La URL no debe cambiar nunca.

Uso: python qr.py   (requiere: pip install segno)
"""
import segno

URL = "https://adrianramos13.github.io/qr-tfm-moni/"

qr = segno.make(URL, error="h")  # corrección alta: sigue leyéndose con algo de suciedad o pliegues
qr.save("qr.svg", scale=10, border=4, dark="#000", light="#fff")  # vectorial, para imprimir
qr.save("qr.png", scale=20, border=4, dark="#000", light="#fff")
print(f"qr.svg / qr.png -> {URL}")
