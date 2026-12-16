/** Local save Worker lifecycle and request/reply correlation. */
export function createSaveWorkerClient(
  createWorker = () => new Worker(new URL("./save-worker.js", import.meta.url)),
) {
  let saveWorker = null;
  let requestNumber = 0;
  const requests = new Map();

  function disposeWorker(reason = "Previous save closed") {
    if (saveWorker) {
      saveWorker.terminate();
      saveWorker = null;
    }
    for (const pending of requests.values()) pending.reject(new Error(reason));
    requests.clear();
  }

  function askWorker(payload, transfer = []) {
    if (!saveWorker) {
      return Promise.reject(new Error("Local save reader is not available"));
    }
    return new Promise((resolve, reject) => {
      const requestId = ++requestNumber;
      requests.set(requestId, { resolve, reject });
      try {
        saveWorker.postMessage({ ...payload, requestId }, transfer);
      } catch (error) {
        requests.delete(requestId);
        reject(error);
      }
    });
  }

  function inspectLocalSave(buffer) {
    disposeWorker();
    const worker = createWorker();
    saveWorker = worker;
    worker.onmessage = ({ data }) => {
      if (saveWorker !== worker) return;
      const pending = requests.get(data?.requestId);
      if (!pending) return;
      requests.delete(data.requestId);
      if (data.type === "error") pending.reject(new Error(data.message));
      else pending.resolve(data.result);
    };
    worker.onerror = (event) => {
      event.preventDefault();
      if (saveWorker !== worker) return;
      disposeWorker("Local save reader failed to load or execute");
    };
    worker.onmessageerror = () => {
      if (saveWorker !== worker) return;
      disposeWorker("Local save reader returned invalid data");
    };
    return askWorker({ type: "read", buffer }, [buffer]);
  }

  return { disposeWorker, askWorker, inspectLocalSave };
}
