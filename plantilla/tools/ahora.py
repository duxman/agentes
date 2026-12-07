#!/usr/bin/env python3
"""Imprime la fecha y hora locales con zona, para la cabecera de los archivos: AAAA-MM-DD HH:MM ±HH:MM.

Los agentes no conocen la hora: la toman de aquí, del reloj del sistema, y no la inventan.
Solo lectura. Uso: python tools/ahora.py
"""
import datetime as dt

ahora = dt.datetime.now().astimezone()
print(ahora.strftime("%Y-%m-%d %H:%M ") + ahora.strftime("%z")[:3] + ":" + ahora.strftime("%z")[3:])
