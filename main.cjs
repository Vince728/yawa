const { app, BrowserWindow, globalShortcut, dialog } = require('electron');
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');
const http = require('http');
let backend = null, win = null;
const PORT = 8765;
function readEnv(file) {
  const out = {};
  for (const line of fs.readFileSync(file, 'utf8').split(/\r?\n/)) {
    const s=line.trim(); if (!s || s.startsWith('#')) continue;
    const i=s.indexOf('='); if(i>0) out[s.slice(0,i).trim()] = s.slice(i+1).trim();
  }
  return out;
}
function waitServer(url, tries=50) {
  return new Promise((resolve,reject)=>{
    const attempt=()=>{
      const req=http.get(url,res=>{res.resume();resolve();});
      req.on('error',()=>{if(--tries<=0) reject(new Error('JARVIS backend did not start.')); else setTimeout(attempt,300);});
    }; attempt();
  });
}
async function start() {
  const cfg=path.join(app.getPath('userData'),'.env');
  if(!fs.existsSync(cfg)) fs.copyFileSync(path.join(__dirname,'..','.env.example'),cfg);
  const env={...process.env,...readEnv(cfg),JARVIS_HOST:'127.0.0.1',JARVIS_PORT:String(PORT)};
  const exe=app.isPackaged ? path.join(process.resourcesPath,'jarvis_backend','jarvis.exe') : path.join(__dirname,'..','backend','jarvis.exe');
  const cwd=path.dirname(exe);
  backend=spawn(exe,[],{cwd,env,windowsHide:true,stdio:'ignore'});
  backend.on('error',e=>dialog.showErrorBox('JARVIS startup error',e.message));
  try { await waitServer(`http://127.0.0.1:${PORT}/`); }
  catch(e){dialog.showErrorBox('JARVIS could not start',e.message+'\nCheck Windows security software and try again.'); app.quit(); return;}
  win=new BrowserWindow({width:1100,height:850,minWidth:720,minHeight:600,backgroundColor:'#06101b',autoHideMenuBar:true,webPreferences:{contextIsolation:true,nodeIntegration:false}});
  await win.loadURL(`http://127.0.0.1:${PORT}/`);
  globalShortcut.register('CommandOrControl+Alt+X',()=>win?.webContents.executeJavaScript("document.getElementById('stop')?.click()"));
}
app.whenReady().then(start);
app.on('will-quit',()=>{globalShortcut.unregisterAll(); if(backend && !backend.killed) backend.kill();});
app.on('window-all-closed',()=>app.quit());
