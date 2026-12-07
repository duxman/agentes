/**
 * Versión: 1.0.0
 * Fecha: 2026-12-07 10:26 +01:00
 * Función: cambia el tema de color y el modo (claro u oscuro) de la página de muestra de los temas.
 * Último cambio: primera versión.
 */
'use strict';

/** Temas de color que existen: clave del archivo (tema-<clave>.css) y nombre que se muestra. */
const TEMAS = new Map([
  ['oceano', 'Océano'],
  ['bosque', 'Bosque'],
  ['atardecer', 'Atardecer'],
  ['cereza', 'Cereza'],
  ['grafito', 'Grafito'],
]);

/** Modos admitidos. «sistema» quita el atributo y deja que decida el navegador. */
const MODOS = ['sistema', 'light', 'dark'];

/**
 * Carga la hoja de colores del tema elegido y escribe su nombre en la página.
 * Sirve para ver el mismo contenido con cada tema sin recargar.
 * @param {string} clave Clave de TEMAS. Cualquier otro valor se ignora: puede venir de la dirección.
 */
function aplicarTema(clave) {
  if (!TEMAS.has(clave)) {
    return;
  }
  const archivo = `tema-${clave}.css`;
  document.getElementById('tema-color').setAttribute('href', archivo);
  document.getElementById('nombre-tema').textContent = TEMAS.get(clave);
  document.getElementById('archivo-tema').textContent = archivo;
  document.getElementById('elegir-tema').value = clave;
}

/**
 * Fija el modo claro u oscuro con el atributo data-theme de <html>, o lo deja en manos del sistema.
 * Es lo mismo que hace una aplicación que ofrece al usuario un interruptor de modo.
 * @param {string} modo Uno de MODOS. Cualquier otro valor se ignora.
 */
function aplicarModo(modo) {
  if (!MODOS.includes(modo)) {
    return;
  }
  if (modo === 'sistema') {
    document.documentElement.removeAttribute('data-theme');
  } else {
    document.documentElement.setAttribute('data-theme', modo);
  }
  document.getElementById('elegir-modo').value = modo;
}

// Al abrir la página, ?tema=bosque&modo=dark elige tema y modo. Lo que llega por la dirección
// no es de fiar: las dos funciones solo aceptan los valores de sus listas.
const parametros = new URLSearchParams(window.location.search);
aplicarTema(parametros.get('tema') ?? 'oceano');
aplicarModo(parametros.get('modo') ?? 'sistema');

// Los dos desplegables cambian tema y modo al momento.
document.getElementById('elegir-tema').addEventListener('change', (evento) => aplicarTema(evento.target.value));
document.getElementById('elegir-modo').addEventListener('change', (evento) => aplicarModo(evento.target.value));
