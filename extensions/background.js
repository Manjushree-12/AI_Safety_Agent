// ==============================
// 🧠 IMPORT INDEXEDDB
// ==============================
importScripts("db.js");

// ==============================
// 📩 RECEIVE MESSAGES FROM CONTENT
// ==============================
chrome.runtime.onMessage.addListener((msg) => {

    if (msg.type === "MESSAGES") {
        processMessages(msg.data);
    }
});

// ==============================
// 🚀 PROCESS MESSAGES
// ==============================
async function processMessages(messages) {

    try {
        let res = await fetch("http://127.0.0.1:5001/analyze", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                messages: messages
            })
        });

        let data = await res.json();

        handleActions(data.results);

    } catch (err) {
        console.log("❌ Backend error:", err);
    }
}

// ==============================
// ⚙️ HANDLE ACTIONS
// ==============================
async function handleActions(results) {

    let finalAction = "SAFE";

    // ✅ Step 1: Save all messages
    for (let r of results) {
        console.log("📡 Action:", r.action, "| Message:", r.message);

        try {
            await saveMessage(r);
        } catch (e) {
            console.log("DB Error:", e);
        }

        // ✅ Step 2: Decide FINAL action
        if (r.action === "BLOCK") {
            finalAction = "BLOCK";
        } 
        else if (r.action === "ALERT_GUARDIAN" && finalAction !== "BLOCK") {
            finalAction = "ALERT_GUARDIAN";
        } 
        else if (r.action === "WARN" && finalAction === "SAFE") {
            finalAction = "WARN";
        }
    }

    // ✅ Step 3: Send ONLY ONE action
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {

        if (!tabs || tabs.length === 0) return;

        chrome.tabs.sendMessage(
            tabs[0].id,
            {
                type: "ACTION",
                action: finalAction
            },
            () => {
                if (chrome.runtime.lastError) {
                    console.log("⚠️ Content script not ready:",
                        chrome.runtime.lastError.message);
                }
            }
        );
    });

    // ✅ Step 4: Handle alert once
    if (finalAction === "ALERT_GUARDIAN") {
        await sendAlertToBackend();
    }
}
