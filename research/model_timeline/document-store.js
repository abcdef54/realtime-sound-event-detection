const storeName = "documents";

function openDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open("rsed-mentor-reports", 1);
    request.onupgradeneeded = () => request.result.createObjectStore(storeName, { keyPath: "id" });
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

async function withDocuments(mode, operation) {
  const database = await openDatabase();
  try {
    return await new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, mode);
      const result = operation(transaction.objectStore(storeName));
      transaction.oncomplete = () => resolve(result?.result);
      transaction.onabort = () => reject(transaction.error);
    });
  } finally {
    database.close();
  }
}

export function listDocuments() {
  return withDocuments("readonly", store => store.getAll());
}

export async function saveDocuments(files) {
  const addedAt = Date.now();
  const entries = files.map(file => ({ id: crypto.randomUUID(), file, addedAt }));
  await withDocuments("readwrite", store => {
    for (const entry of entries) store.add(entry);
  });
  return entries;
}
