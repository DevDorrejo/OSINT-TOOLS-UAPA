## Corrección para tiempos de espera de crt.sh

La versión 2 usa hasta tres intentos y un tiempo de lectura de 90 segundos. Si `crt.sh`
sigue sin responder, el proceso ya no se detiene: se guardará la explicación en
`resultados/estado_crtsh.txt` y se continuará con el dominio y las URLs oficiales
configuradas. Los valores pueden cambiarse en `config.json`.


# Kit OSINT pasivo — DGII para openSUSE

Este conjunto de scripts está adaptado para **openSUSE Leap y Tumbleweed**. La actividad se limita al reconocimiento pasivo del dominio `dgii.gov.do`.

## Límites éticos

Los scripts solo realizan consultas DNS públicas, consultas a Certificate Transparency, visitas normales a URLs oficiales indicadas manualmente, descarga controlada de PDF públicos, lectura local de metadatos, geolocalización aproximada de IP y capturas de páginas públicas.

No realizan escaneo de puertos, fuerza bruta, prueba de credenciales, explotación, fuzzing, enumeración de usuarios ni evasión de controles.

## 1. Descomprimir y entrar en la carpeta

```bash
unzip Kit_OSINT_Pasivo_DGII_openSUSE.zip
cd kit_osint_pasivo_dgii
```

## 2. Dar permisos de ejecución

```bash
chmod +x ./*.sh
```

## 3. Instalar el entorno

```bash
./instalar_opensuse.sh
```

El instalador usa `zypper` solo cuando falta Python o pip, crea `.venv` y coloca allí todas las librerías. El uso de un entorno virtual evita modificar los paquetes Python administrados por el sistema.

Puedes verificar el entorno con:

```bash
./verificar_entorno.sh
```

## 4. Ejecutar la recolección base

```bash
./ejecutar_base.sh
```

Genera principalmente:

- `resultados/dns_records.csv`
- `resultados/subdominios.csv`
- `resultados/subdominios_crtsh.txt`
- `resultados/paginas_publicas.csv`
- `resultados/correos.csv`
- `resultados/pdfs_encontrados.txt`
- `resultados/geolocalizacion.csv`
- `resultados/diccionario.txt`

## 5. Procesar documentos públicos

Revisa `resultados/pdfs_encontrados.txt` y copia de dos a cinco URLs oficiales y relevantes en `pdfs_seleccionados.txt`. Después ejecuta:

```bash
./procesar_pdfs.sh
```

Esto descarga únicamente los PDF seleccionados y genera `resultados/metadatos.csv`.

También puedes descargar manualmente documentos públicos y colocarlos en `documentos/`; luego ejecuta directamente:

```bash
.venv/bin/python 04_metadatos_pdf.py
```

## 6. Capturas públicas opcionales

Instala Playwright y Chromium:

```bash
./instalar_capturas_opensuse.sh
```

Revisa primero `urls_login.txt`. Luego toma las capturas:

```bash
./tomar_capturas.sh
```

Las imágenes se guardan en `capturas/`. El script no introduce credenciales ni envía formularios. Si el Chromium descargado por Playwright no inicia, el script busca un navegador compatible instalado en el sistema.

## Ejecución manual

Con el entorno ya instalado, cada módulo puede ejecutarse así:

```bash
.venv/bin/python 01_dns_ct.py
.venv/bin/python 02_web_publica.py
.venv/bin/python 03_descargar_pdfs.py
.venv/bin/python 04_metadatos_pdf.py
.venv/bin/python 05_geolocalizacion.py
.venv/bin/python 06_diccionario.py
.venv/bin/python 07_capturas_publicas.py
```

## Solución de problemas

### `Permission denied`

```bash
chmod +x ./*.sh
```

### No se puede crear `.venv`

```bash
sudo zypper install python3-virtualenv
python3 -m virtualenv .venv
```

Después vuelve a ejecutar `./instalar_opensuse.sh`.

### Error de certificado o proxy

No desactives la validación TLS. Comprueba la fecha del sistema, el proxy institucional y los certificados raíz de openSUSE.

### Playwright no inicia Chromium

Las capturas son opcionales. Puedes abrir la página pública en tu navegador y realizar la captura manualmente. No introduzcas credenciales ni intentes autenticarte.

## Archivos para preparar el informe

Comparte:

- la carpeta `resultados/`;
- las capturas relevantes;
- entre dos y cinco PDF públicos analizados;
- la fecha de consulta;
- cualquier error u observación presentada durante la ejecución.

Revisa manualmente cada hallazgo y conserva la URL pública de su fuente.
