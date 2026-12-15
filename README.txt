JARVIS ADVANCED DESKTOP - WINDOWS INSTALLER SOURCE

This is the PROJECT SOURCE, not the finished installer. GitHub Actions builds the Windows .exe for you.
The installed app bundles its Python backend; Python and Node.js are not needed on the target PC.

IMPORTANT: Upload the CONTENTS of this folder to the ROOT of your GitHub repository.
Do not upload this ZIP as one file. The repository root must directly contain jarvis.py, package.json,
.env.example, the static folder, the electron folder, and .github/workflows/build-windows.yml.

BUILD STEPS
1. Create a GitHub repository.
2. Extract this ZIP on your computer.
3. Open the extracted folder. Select everything INSIDE it, including the hidden .github folder.
4. Upload those files/folders to the ROOT of your GitHub repository, preserving folder paths.
5. On GitHub, open Actions.
6. Select "Build JARVIS Windows Installer".
7. Click "Run workflow", then confirm with the green button.
8. Open the completed run. Under Artifacts, download "JARVIS-Windows-Installer".
9. Extract the downloaded artifact ZIP and run JARVIS-Advanced-Setup-1.0.0.exe.

FIRST RUN
The app creates a private .env settings file in its Windows user-data folder. The default PIN is
change-this-pin unless you change JARVIS_PIN in that .env file. Change it to a private PIN before use.
Add your own OPENAI_API_KEY to enable online AI chat. Without an API key, the approved local
commands still work. Never share your PIN or API key.

SAFETY
The app uses a limited allowlist of local actions. It does not provide arbitrary shell execution,
file deletion, registry changes, antivirus disabling, or disk formatting. Emergency Stop blocks
new commands. Closing the desktop app shuts down its backend. The desktop build binds to localhost.
