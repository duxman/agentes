/*
 * Versión: 0.1.0
 * Fecha: 2026-11-21 18:00 +01:00
 * Función: lee los pedidos embebidos en index.html, los pinta en la tabla y los filtra por cliente.
 * PoC: visor-pedidos
 */
"use strict";

/**
 * Lee el bloque de datos de la página. Usa textContent, que nunca interpreta HTML.
 * @returns {{pedidos: Array<{id: string, cliente: string, importe: number}>}} los datos del visor
 */
function leerDatos() {
  return JSON.parse(document.getElementById("datos").textContent);
}

/**
 * Pinta las filas de los pedidos que pasan el filtro y actualiza el resumen.
 * Cada celda se crea con createElement y se rellena con textContent: un dato con «<» se ve, no se ejecuta.
 * @param {Array<{id: string, cliente: string, importe: number}>} pedidos lista completa
 * @param {string} filtro texto que debe contener el cliente (sin distinguir mayúsculas)
 */
function pintar(pedidos, filtro) {
  const cuerpo = document.querySelector("#tabla tbody");
  cuerpo.replaceChildren();
  const buscado = filtro.trim().toLowerCase();
  const visibles = pedidos.filter((p) => p.cliente.toLowerCase().includes(buscado));
  for (const p of visibles) {
    const fila = document.createElement("tr");
    for (const valor of [p.id, p.cliente, p.importe.toFixed(2)]) {
      const celda = document.createElement("td");
      celda.textContent = valor;
      fila.appendChild(celda);
    }
    cuerpo.appendChild(fila);
  }
  document.getElementById("resumen").textContent = `${visibles.length} de ${pedidos.length} pedidos`;
}

// Arranque: pinta todo y vuelve a pintar cada vez que cambia el filtro.
const datos = leerDatos();
const filtro = document.getElementById("filtro");
pintar(datos.pedidos, "");
filtro.addEventListener("input", () => pintar(datos.pedidos, filtro.value));
