const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('widget', {
  modelStatus: () => ipcRenderer.invoke('api:model-status'),
  loadModel: () => ipcRenderer.invoke('api:model-load'),
  unloadModel: () => ipcRenderer.invoke('api:model-unload'),
  listTasks: () => ipcRenderer.invoke('api:tasks'),
  parse: (text) => ipcRenderer.invoke('api:parse', text),
  deleteTask: (id) => ipcRenderer.invoke('api:delete-task', id),
  setHeight: (height) => ipcRenderer.invoke('ui:set-height', height),
});
