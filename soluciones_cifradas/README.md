# Soluciones cifradas · S7, S10 y S13

Este directorio guarda las soluciones **antes de la clase**, pero únicamente cifradas. El repositorio es público: aquí no se versiona jamás una solución en texto plano.

El texto plano vive en `soluciones_privadas/`, que está en `.gitignore`. De este directorio solo se hace commit del archivo `.enc`.

---

## Estado

| Sesión | Fecha | Publica | Texto plano | Cifrada |
|---|---|---|---|---|
| **S7** · De las reglas al modelo | 2026-09-01 | **20:15** | `soluciones_privadas/S7.sql` ✅ | **`S7.sql.enc` ✅ lista** |
| S10 · ¿SQL o NoSQL? | 2026-09-08 | 20:00 | — | — |
| S13 · Laboratorio BigQuery | 2026-09-15 | 20:00 | — | — |

**La S7 tiene un archivo cifrado registrado.** El estado efectivo se verifica con el planificador antes de una publicación autorizada. El secret `SOLUTIONS_PASSPHRASE` está configurado y `S7.sql.enc` versionada. Comprobado antes de subirla: se descifra byte a byte idéntica al original **pasando la frase por variable de entorno**, que es exactamente como lo hace el workflow, y el modelo resultante corre en SQLite (11 tablas, 10 claves foráneas).

> **Cuidado al generar la contraseña en Windows.** Git Bash deja pegado un retorno de carro que `tr -d` no quita si solo le pides el salto de línea. La frase del archivo deja de ser la misma que la del secret, y el descifrado falla con `bad decrypt` **el día de la clase**, sin que nadie lo vea venir. Quita los dos caracteres y comprueba la longitud antes de cifrar: 48 para `openssl rand -hex 24`, ni uno más.

---

## Para la S10 y la S13, cuando toque

Desde Git Bash, con el secret ya configurado en tu máquina:

```bash
export SOLUTIONS_PASSPHRASE='la frase que guardaste en GitHub'

openssl enc -aes-256-cbc -pbkdf2 -salt \
  -in  soluciones_privadas/S7.sql \
  -out soluciones_cifradas/S7.sql.enc \
  -pass env:SOLUTIONS_PASSPHRASE
```

Comprueba que se descifra bien **antes** de subirlo, que es el único momento en que puedes darte cuenta:

```bash
openssl enc -d -aes-256-cbc -pbkdf2 \
  -in soluciones_cifradas/S7.sql.enc \
  -pass env:SOLUTIONS_PASSPHRASE | head -20
```

Y luego:

```bash
git add soluciones_cifradas/S7.sql.enc
git commit -m "Solución cifrada de la sesión 7"
```

Si `git status` llega a mostrar `soluciones_privadas/`, **para**: algo se rompió en el `.gitignore`.

---

## Configuración, una sola vez

En GitHub: `Settings → Secrets and variables → Actions → New repository secret`.

- Nombre: `SOLUTIONS_PASSPHRASE`
- Valor: una frase larga y aleatoria que no uses en ningún otro sitio.

Guárdala también donde puedas recuperarla: **sin ella, un `.enc` ya subido no se puede volver a abrir.**

---

## Qué ocurre el día de la clase

El workflow `.github/workflows/publicar-soluciones.yml` comprueba cada hora
(minuto 20 UTC), cuando está habilitado. El manifiesto
`assets/learning/learning-plan.json` determina las fechas, la zona Bogotá y
las horas, con un suelo de las 20:00. La planificación nunca lee secretos ni
espera dentro del trabajo. El cron solo selecciona las soluciones cuya fecha
es hoy y cuyo horario ya pasó, sin reemplazar las existentes.

Una ejecución atrasada que llegue después de medianoche no debe liberar
respuestas automáticamente: informa la deuda de publicación. Una sesión
vencida requiere revisión y autorización explícita del docente para
recuperarla. El historial de Actions no garantiza puntualidad.

En `Run workflow` la opción «publish» está desactivada por defecto: la
ejecución registra futuras, publicadas, listas hoy, vencidas y bloqueadas.
Para publicar manualmente, el docente aprueba la sesión específica y activa
«publish» desde main. La fecha/hora debe haber llegado, la sesión debe estar
programada en el manifiesto y el cifrado debe existir. Nunca se publica antes
de la hora del plan ni se sobrescribe una solución.

El trabajo de publicación está separado de la planificación: el secreto
solo se entrega al paso de descifrado cuando hay una selección válida.
Se descifra en un directorio temporal sin subir artefactos, se confirma un
resultado no vacío y se hace push sin forzar ni resolver conflictos de
forma automática.

---

## La S7 no es una consulta, es un esquema

Las S10 y S13 entregan SQL de consulta. La S7 entrega un **modelo conceptual**, así que su «solución» es el modelo de referencia escrito como `CREATE TABLE` comentado:

- corre tal cual en SQLite (11 tablas, 10 claves foráneas, 3 índices);
- **cada** columna obligatoria, restricción y clave foránea cita el número de la regla que la justifica, y las que no citan ninguna van marcadas «sin regla»;
- lleva una sección final con **las ocho reglas de las diez que el esquema no puede defender**, y dónde tiene que vivir cada una;
- y otra con **las cinco preguntas que siguen sin respuesta**, para llevárselas a la dueña.

Encaja en el mecanismo sin tocarlo —el workflow solo descifra un archivo y lo escribe en `Scripts/`— y adelanta medio paso de la sesión 9, donde ese mismo esquema se lleva a Azure SQL.

Se abre a las **20:15** a propósito: el debrief termina a las 20:02, y publicarla antes la dejaría disponible mientras todavía se está discutiendo.
