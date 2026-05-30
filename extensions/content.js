console.log("🚀 Content script loaded");

const DB_NAME = "ChatSafetyDB";
const STORE_NAME = "messages";

let lockOverlay = null;
let processedMessages = new Set();

// ==============================
// 📦 DB
// ==============================
function initDB() {
    return new Promise((resolve, reject) => {
        let request = indexedDB.open(DB_NAME, 1);

        request.onupgradeneeded = (e) => {
            let db = e.target.result;
            if (!db.objectStoreNames.contains(STORE_NAME)) {
                db.createObjectStore(STORE_NAME, { autoIncrement: true });
            }
        };

        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
    });
}

async function saveToDB(message, action) {
    const db = await initDB();
    const tx = db.transaction(STORE_NAME, "readwrite");
    const store = tx.objectStore(STORE_NAME);

    store.add({
        message,
        action,
        timestamp: Date.now()
    });
}

async function getBlockFrequency() {
    const db = await initDB();
    const tx = db.transaction(STORE_NAME, "readonly");
    const store = tx.objectStore(STORE_NAME);

    return new Promise((resolve) => {
        const req = store.getAll();

        req.onsuccess = () => {
            const data = req.result;

            const last10min = Date.now() - 10 * 60 * 1000;

            const blocks = data.filter(
                m => m.action === "BLOCK" && m.timestamp > last10min
            );

            resolve(blocks.length);
        };
    });
}

// ==============================
// 📩 EXTRACT MESSAGES
// ==============================
function extractMessages() {
    let nodes = document.querySelectorAll('span[dir="ltr"]');

    let messages = [];

    nodes.forEach(node => {
        let text = node.innerText.trim();

        if (text && text.length < 100) {
            messages.push(text);
        }
    });

    return messages.slice(-5);
}

// ==============================
// 📤 SEND TO BACKEND
// ==============================
setInterval(() => {

    let messages = extractMessages();
    let newMessages = messages.filter(m => !processedMessages.has(m));

    if (newMessages.length === 0) {
        console.log("⏭️ No new messages");
        return;
    }
    newMessages.forEach(m => processedMessages.add(m));
    console.log("📩 New Messages:", newMessages);
    chrome.runtime.sendMessage({
        type: "MESSAGES",
        data: newMessages
    });

}, 5000);

// ==============================
// 📥 ACTION HANDLER
// ==============================
chrome.runtime.onMessage.addListener(async (msg) => {

    if (msg.type === "ACTION") {

        await saveToDB(msg.message, msg.action);
        console.log("📥 Received action:", msg);
        if (msg.action === "WARN") {
            showWarning("⚠️ Warning detected");
        }

        if (msg.action === "BLOCK") {

            showWarning("🚫 Blocked");

            const freq = await getBlockFrequency();

            //if (freq >= 3) {
            //   setLock("ALERT_GUARDIAN");
             //   showWarning("🚨 Escalated to Guardian Alert");
            //    return;
           // }

            setLock("BLOCK", 10000);
        }

        if (msg.action === "ALERT_GUARDIAN") {
            setLock("ALERT_GUARDIAN");
        }
    }
});

// ==============================
// 🔒 LOCK SYSTEM
// ==============================
function setLock(type, duration = null) {
    let unlockTime = duration ? Date.now() + duration : null;

    chrome.storage.local.set({ lockType: type, unlockTime });

    applyLock(type);
}

function applyLock(type) {

    if (lockOverlay) return;

    lockOverlay = document.createElement("div");

    lockOverlay.style = `
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.9);
        color: white;
        display: flex;
        justify-content: center;
        align-items: center;
        font-size: 24px;
        z-index: 999999;
    `;

    lockOverlay.innerText =
        type === "BLOCK"
            ? "🚫 Chat Blocked"
            : "🚨 Guardian Alert";

    document.body.appendChild(lockOverlay);
}

// ==============================
// 🔓 UNLOCK CHECK
// ==============================
setInterval(() => {

    chrome.storage.local.get(["lockType", "unlockTime"], (data) => {

        if (!data.lockType) return;

        if (data.unlockTime && Date.now() > data.unlockTime) {
            unlockUI();
        }
    });

}, 2000);

function unlockUI() {
    if (lockOverlay) {
        lockOverlay.remove();
        lockOverlay = null;
    }

    chrome.storage.local.set({ lockType: null, unlockTime: null });

    showWarning("✅ Unlocked");
}

// ==============================
// ⚠️ WARNING UI
// ==============================
function showWarning(text) {

    let div = document.createElement("div");

    div.innerText = text;
    div.style = `
        position: fixed;
        top: 20px;
        right: 20px;
        background: red;
        color: white;
        padding: 10px;
        z-index: 99999;
    `;

    document.body.appendChild(div);

    setTimeout(() => div.remove(), 3000);
}