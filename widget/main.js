// Electron main process for the Sidequest desktop widget.
//
// The window is frameless and transparent, stays at the bottom of the z-order
// (above the desktop, below every app) and talks to the FastAPI backend on
// localhost through net.fetch, so no CORS setup is needed.

const { app, BrowserWindow, ipcMain, net, screen } = require('electron');
const path = require('node:path');

const API_BASE = process.env.WIDGET_API_BASE || 'http://localhost:8000';
const WIDGET_WIDTH = 440;
const BASE_HEIGHT = 645;
const EDGE_MARGIN = 32;

let win = null;

function createWindow() {
  const area = screen.getPrimaryDisplay().workArea;

  win = new BrowserWindow({
    width: WIDGET_WIDTH,
    height: BASE_HEIGHT,
    x: area.x + area.width - WIDGET_WIDTH - EDGE_MARGIN,
    y: area.y + EDGE_MARGIN,
    frame: false,
    transparent: true,
    resizable: false,
    movable: false,
    minimizable: false,
    maximizable: false,
    fullscreenable: false,
    skipTaskbar: true,
    hasShadow: false,
    show: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  win.loadFile(path.join(__dirname, 'index.html'));

  win.once('ready-to-show', () => {
    win.showInactive();
    sendToBottom(win);
    if (process.env.WIDGET_DEBUG === '1') {
      win.webContents.openDevTools({ mode: 'detach' });
    }
  });

  // After the user works in another window, drop behind it again.
  win.on('blur', () => sendToBottom(win));

  win.on('closed', () => {
    win = null;
  });
}

// --- Keep the widget at the bottom of the z-order ---------------------------
//
// A window reparented into the desktop's WorkerW layer cannot receive mouse
// input: the desktop icon view (SHELLDLL_DefView) sits above it and swallows
// every click. So the widget stays a normal top-level window and is only
// pushed to the bottom of the z-order: above the desktop, below every app.

function sendToBottom(browserWindow) {
  if (process.platform !== 'win32') return;

  try {
    const koffi = require('koffi');
    const user32 = koffi.load('user32.dll');
    const SetWindowPos = user32.func(
      'bool __stdcall SetWindowPos(uintptr_t hwnd, uintptr_t insertAfter, int x, int y, int cx, int cy, uint32_t flags)'
    );

    const handle = browserWindow.getNativeWindowHandle();
    const hwnd =
      handle.length >= 8
        ? handle.readBigUInt64LE(0)
        : BigInt(handle.readUInt32LE(0));

    const HWND_BOTTOM = 1n;
    const SWP_NOSIZE = 0x0001;
    const SWP_NOMOVE = 0x0002;
    const SWP_NOACTIVATE = 0x0010;

    SetWindowPos(hwnd, HWND_BOTTOM, 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE | SWP_NOACTIVATE);
  } catch (error) {
    console.warn('Could not move the widget to the bottom of the z-order:', error);
  }
}

// --- Backend calls ---------------------------------------------------------

async function api(pathname, options = {}) {
  try {
    const response = await net.fetch(`${API_BASE}${pathname}`, {
      ...options,
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    });
    const text = await response.text();
    const data = text ? JSON.parse(text) : null;
    return {
      ok: response.ok,
      status: response.status,
      data,
      error: response.ok ? null : (data && data.detail) || text || `HTTP ${response.status}`,
    };
  } catch (error) {
    return {
      ok: false,
      status: 0,
      data: null,
      error: `Cannot reach the backend at ${API_BASE}. Is it running?`,
    };
  }
}

ipcMain.handle('api:model-status', () => api('/api/model/status'));
ipcMain.handle('api:model-load', () => api('/api/model/load', { method: 'POST' }));
ipcMain.handle('api:model-unload', () => api('/api/model/unload', { method: 'POST' }));
ipcMain.handle('api:tasks', () => api('/api/tasks'));
ipcMain.handle('api:parse', (_event, text) =>
  api('/api/parse', { method: 'POST', body: JSON.stringify({ text }) })
);
ipcMain.handle('api:delete-task', (_event, id) =>
  api(`/api/tasks/${encodeURIComponent(id)}`, { method: 'DELETE' })
);

// The renderer asks for a taller window when the error strip shows.
ipcMain.handle('ui:set-height', (_event, height) => {
  if (!win) return;
  const next = Math.max(BASE_HEIGHT, Math.ceil(height));
  const [width] = win.getContentSize();
  win.setContentSize(width, next);
});

// --- Lifecycle -------------------------------------------------------------

app.whenReady().then(() => {
  createWindow();

  // Start with Windows, so the widget is there without opening it.
  app.setLoginItemSettings({
    openAtLogin: true,
    path: process.execPath,
    args: app.isPackaged ? [] : [app.getAppPath()],
  });
});

app.on('window-all-closed', () => app.quit());
