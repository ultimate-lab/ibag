# iBag para Android

iBag conserva el horario, las asignaturas, sus colores y el material de la versión Python original. La pantalla se adapta al teléfono: selecciona un día de la semana, consulta las clases y marca el material conforme preparas la mochila. La configuración permite editar asignaturas y material, cambiar colores y elegir los días de cada clase. La versión Android usa Kivy 2.3.2 con Python 3.14.2. El APK requiere Android 7.0 o posterior y un dispositivo con procesador ARM de 64 bits.

## Compilar el APK en Windows

La compilación de Android con Buildozer se ejecuta en Linux. Este proyecto está preparado para compilarse desde Ubuntu 24.04 en WSL. Si WSL aún no está instalado, abre PowerShell y ejecuta:

```powershell
wsl --install -d Ubuntu-24.04
```

Si Windows lo pide, reinicia el equipo y abre Ubuntu desde el menú Inicio. Después, ejecuta en Ubuntu:

```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip python3.12-venv \
  autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev \
  libtinfo6 libffi-dev libssl-dev cmake automake autopoint gettext
python3.12 -m venv ~/ibag-build-env
source ~/ibag-build-env/bin/activate
python -m pip install --upgrade pip buildozer setuptools "Cython==0.29.34"
mkdir -p ~/ibag
cp -r /mnt/c/Users/graci/OneDrive/Escritorio/NO_TOCAR/Proyectos/APPS/iBag/. ~/ibag/
cd ~/ibag
buildozer android debug
```

La primera compilación descarga Android SDK/NDK y puede tardar un rato. Buildozer deja el APK ARM64 en `bin/`, con un nombre parecido a `ibag-1.0.1-arm64-v8a-debug.apk`. Copia ese archivo a Windows con:

```bash
cp bin/*.apk /mnt/c/Users/graci/OneDrive/Escritorio/NO_TOCAR/Proyectos/APPS/iBag/
```

## Datos y copias de seguridad

En Android, iBag guarda los cambios en el almacenamiento privado de la aplicación. En **Configuración** puedes copiar la configuración al portapapeles para guardarla, o pegar una copia para recuperarla. En el escritorio se conservan los diálogos de abrir y guardar archivos JSON.

## Icono

`icon.png` es el icono cuadrado de 512 × 512 píxeles que Buildozer incluye en el APK.
