# Contrato del corpus y sus metadatos

En este documento se definen los tipos de documentos con los que contará nuestro RAG. Además, se establecerá la metodología para el 'chuncking' junto con el esquema de metadatos que seguirá cada fragmento.

Existirán una serie de metadatos obligatorios que serán obligatorios de especificar (independientemente del tipo de documento al que pertenezca dicho chunk). Por su parte, existirán otros metadatos que serán específicos al tipo de documento.

## Tipos de documentos

  * **Earnings-calls**: Es la transcripción de la coferencia que organizan el Director Ejecutivo (CEO) y el Director Financiero (CFO) con analistas e inversores tras publicar sus resultados trimestrales. En ella los directivos explican los motivos detrás de los números con sus propias palabras, comparten sus previsiones futuras (*guidance*)  y responden a preguntas directas de los analistas. Esto le permite al LLM evaluar el tono de la directiva, identificar expectativas futuras y extraer explicaciones habladas sobre los  eventos más recientes.
  * **10-K**: Es un documento especial y altamente regulado que las empresas cotizadas están obligadas a presentar una vez al año ante el organismo regulador. En este informe, la compañía explica detalladamente cuánto dinero ingresó y gastó, e incluye una lista transparente de todos los riesgos que amenazan a la empresa. Es de gran utilidad ya que le da al asistente una base de conocimiento oficial y completa para responder preguntas sobre la salud financiera, la contabilidad oficial  y la estrategia a largo plazo de la empresa.

## Propuesta de esquema de metadatos

### Esquema común de metadatos
| Campo | Tipo | Obligatorio | Descripción |
|---|---|---|---|
| `company` | string | Sí | Nombre de la empresa a la que pertenece el documento. |
| `ticker` | string | Sí | Símbolo bursátil de la empresa. |
| `document_type` | string | Sí | Tipo de documento: `10-K` o `earnings_call`. |
| `document_id` | string | Sí | Identificador único del documento original dentro del corpus. |
| `fiscal_year` | string | Sí | Ejercicio fiscal al que corresponde el documento. |
| `chunk_id` | string | Sí | Identificador único del fragmento dentro del corpus. |
| `chunk_index` | integer | Sí | Posición secuencial del fragmento dentro del documento original. |

### Metadatos específicos del documento
| Campo | Tipo | 10-K | Earnings call | Descripción |
|---|---|---|---|---|
| `filing_date` | string (date) | Obligatorio | | Fecha de presentación oficial del documento ante la SEC. |
| `accession_number` | string | Obligatorio | | Identificador único de la presentación documental en la SEC EDGAR. |
| `fiscal_quarter` | integer | | Obligatorio | Trimestre fiscal al que corresponde la conferencia de resultados (1-4). |
| `event_date` | string (date) | | Obligatorio | Fecha en la que se celebra la conferencia de resultados. |
| `transcript_section` | string | | Obligatorio | Parte de la transcripción a la que pertenece el fragmento, por ejemplo, `prepared_remarks` o `qa`. |
| `exchange_id`                     | string       |  | Opcional            | Identificador de un par pregunta respuesta entre analista y directivo.                                                                                                   |


## Estrategia de particionado (*chunking*)

Se aplicará una estrategia de particionado diferente en función del tipo de documento, teniendo en cuenta su estructura y organización interna.

### Earnings calls

El particionado de las transcripciones de earnings calls se realizará siguiendo una estrategia jerárquica:

1. **Particionado por secciones:** se identificará la estructura principal de la transcripción, diferenciando entre `prepared_remarks` y `qa`.

2. **Particionado de prepared remarks:** se agruparán párrafos relacionados temáticamente, respetando los cambios de hablante y procurando no superar el tamaño objetivo de tokens establecido.

3. **Particionado de Q&A:** se identificarán las intervenciones de los participantes para establecer relaciones entre las preguntas de los analistas y las respuestas de los directivos. Cada intercambio constituirá una unidad semántica de referencia.

4. **Control del tamaño de los chunks:** cuando un intercambio de Q&A supere el tamaño máximo establecido, se dividirá en varios chunks. En estos casos, se conservará la pregunta original como contexto en los fragmentos que contengan partes de la respuesta.

5. **Identificación de intervenciones:** cada intervención conservará información sobre su tipo (`question` o `answer`), hablante y cargo, permitiendo identificar correctamente a los participantes aunque un chunk contenga varias intervenciones.

Se utilizará un identificador común (`exchange_id`) para relacionar todos los chunks pertenecientes al mismo intercambio.

### Informes anuales 10-K

El particionado de los informes 10-K se realizará respetando su estructura documental:

1. **Particionado por secciones:** se identificarán las secciones principales del informe (por ejemplo, Item 1, Item 1A, Item 7 e Item 8).

2. **Particionado por párrafos:** dentro de cada sección se agruparán párrafos relacionados temáticamente, procurando mantener la coherencia semántica de cada chunk.

3. **Control del tamaño de los chunks:** cuando una agrupación de párrafos supere el tamaño máximo establecido, se dividirá en fragmentos más pequeños, utilizando los límites entre párrafos y, cuando sea necesario, entre oraciones.

4. **Tratamiento de tablas:** las tablas financieras se procesarán preservando sus encabezados, unidades y relaciones entre filas y columnas, evitando fragmentaciones que hagan perder su significado.

En ambos tipos documentales se establecerán un tamaño objetivo y un tamaño máximo de tokens. Se priorizará la conservación de unidades semánticas completas frente a la obtención de chunks de tamaño uniforme.

---
*EXTRA:* Como punto de partida propondremos estos **límites de tokens**:

| Parámetro | Valor inicial |
| ---|---:|
| Tamaño objetivo | 500 tokens |
| Tamaño máximo | 800 tokens |
| Overlap | 50 tokens |
