Evidencia histórica de latencia y costo
Fecha de las corridas: 23-11-2026
Modelo registrado: gemini-3.6-flash
Número de corridas: 4

| Métrica | Resultado agregado |
|---|---:|
| Latencia total mínima | 31716.3 ms |
| Latencia total máxima | 37332.88 ms |
| Latencia total promedio | 35523.04 ms |
| Búsqueda/embeddings promedio | 1843.13 ms |
| Generación promedio | 33679.51 ms |
| Tokens de entrada acumulados | 1510 |
| Tokens de salida acumulados | 3736 |
| Costo estimado mínimo | USD 0.002093 |
| Costo estimado máximo | USD 0.002923 |
| Costo estimado promedio | USD 0.002448 |

Alcance y limitaciones
Estos valores son un resumen de cuatro mediciones ya registradas para consultas NurseFlow. En las cuatro corridas se usó k=3 salvo la última (k=6); se recuperaron 3, 3, 3, 6 fragmentos respectivamente. El coste es estimado, no una factura del proveedor.

Los archivos originales incluían preguntas, respuestas y payloads completos. Se excluyeron del paquete por privacidad; se conserva solo el agregado no identificable. La nueva instrumentación escribe trace_id, latencias y tokens sin texto crudo en logs/consumo_latencia.jsonl. Para calcular coste en nuevas consultas define NURSEFLOW_USD_INPUT_MILLION y NURSEFLOW_USD_OUTPUT_MILLION con tarifas vigentes del proveedor; si no están configuradas, el campo coste queda null y no se inventa un precio.

Pendiente de la corrida final: ejecutar el servicio con la clave del evaluador y conservar el nuevo registro minimizado. No se afirma que esta corrida final haya sido ejecutada desde el paquete preparado.