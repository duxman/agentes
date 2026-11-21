# Petición para el Analista funcional

Rellena lo que sepas; lo que dejes en blanco, el Analista te lo preguntará. Adaptado de la plantilla de entrada aportada por el usuario (`INPUT_TEMPLATE`).

## Qué necesitas

- **Sistema o módulo:** <ej. gestión de siniestros>
- **Qué quieres conseguir y para quién:** <ej. que los operadores abran y liquiden siniestros sin pasar por tres pantallas>
- **Cómo sabrás que funciona:** <ej. un siniestro estándar se liquida en menos de 2 minutos>

## Quién lo usa

- <ej. operador de APEX>, <ej. sistema de la aseguradora vía webhook>, <ej. proceso de peritaje>

## Reglas de negocio (con números exactos)

1. <ej. un siniestro de importe estrictamente mayor que 5.000,00 € requiere dos aprobadores distintos>
2. <ej. se avisa a la aseguradora por webhook en menos de 3 s desde la aprobación>

## Datos que entran

- <ej. importe en euros con dos decimales; fecha del siniestro, no futura; póliza existente>

## Restricciones y contexto

- **Tecnología impuesta:** <ej. Oracle 19c, APEX, Spring Boot 4, Python>
- **Volumen y tiempos:** <ej. 50.000 operaciones al día; pantallas en menos de 1,5 s>
- **Sistemas o datos que ya existen:** <ej. reutilizar la tabla T_SINIESTROS_HIST>
- **Plazos o normativa:** <…>

## Lo que no entra

- <…>
