// ==UserScript==
// @name         YouTube Downloader Button
// @namespace    http://tampermonkey.net/
// @version      0.2
// @description  Adds a download button to YouTube videos that sends the URL to a local FastAPI server for yt-dlp download.
// @author       Gemini
// @match        *://*.youtube.com/*
// @grant        GM_xmlhttpRequest
// @connect      127.0.0.1
// @connect      localhost
// ==/UserScript==

(function() {
    'use strict';

    console.warn('YouTube Downloader Script: Started (Check for this message to confirm script is running)');

    const SERVER_URL = 'http://127.0.0.1:8000'; // Ensure this matches your FastAPI server address and port

    function addButton() {
        // Only run on video pages
        if (!window.location.href.includes('/watch?v=')) {
            const existingBtn = document.getElementById('yt-dlp-download-button');
            if (existingBtn) existingBtn.remove();
            return;
        }

        // Check if the button already exists to prevent duplicates
        if (document.getElementById('yt-dlp-download-button')) {
            return;
        }

        const downloadButton = document.createElement('button');
        downloadButton.id = 'yt-dlp-download-button';
        
        // Estilo do Botão Flutuante
        downloadButton.style.position = 'fixed';
        downloadButton.style.bottom = '20px';
        downloadButton.style.right = '20px';
        downloadButton.style.zIndex = '9999';
        downloadButton.style.backgroundColor = '#cc0000'; // Vermelho YouTube
        downloadButton.style.color = '#ffffff';
        downloadButton.style.border = 'none';
        downloadButton.style.borderRadius = '4px';
        downloadButton.style.padding = '10px 16px';
        downloadButton.style.cursor = 'pointer';
        downloadButton.style.fontSize = '14px';
        downloadButton.style.fontWeight = 'bold';
        downloadButton.style.boxShadow = '0 4px 8px rgba(0,0,0,0.3)';
        downloadButton.style.display = 'inline-flex';
        downloadButton.style.alignItems = 'center';
        downloadButton.style.justifyContent = 'center';
        downloadButton.style.fontFamily = 'Roboto, Arial, sans-serif';

        // Create icon container
        const iconDiv = document.createElement('div');
        iconDiv.style.width = '24px';
        iconDiv.style.height = '24px';
        iconDiv.style.marginRight = '8px';
        iconDiv.setAttribute('aria-hidden', 'true');

        // Create SVG
        const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('viewBox', '0 0 24 24');
        svg.setAttribute('preserveAspectRatio', 'xMidYMid meet');
        svg.setAttribute('focusable', 'false');
        svg.style.cssText = 'pointer-events: none; display: block; width: 100%; height: 100%; fill: currentColor;';

        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');

        const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
        path.setAttribute('d', 'M17 18H19V20H17V18ZM17 11H19V17H17V11ZM12 6L6 12H10V18H14V12H18L12 6Z');

        g.appendChild(path);
        svg.appendChild(g);
        iconDiv.appendChild(svg);

        // Create text span
        const textSpan = document.createElement('span');
        textSpan.textContent = 'Download';
        textSpan.style.fontWeight = 'bold';

        downloadButton.appendChild(iconDiv);
        downloadButton.appendChild(textSpan);

        document.body.appendChild(downloadButton);
        
        console.warn('YouTube Downloader Button: Floating button successfully added to page!');

        downloadButton.addEventListener('click', async () => {
            const videoUrl = window.location.href;
            downloadButton.disabled = true;
            textSpan.textContent = 'Requesting...';
            downloadButton.style.backgroundColor = '#555';

            try {
                // Use GM_xmlhttpRequest for CORS requests in Tampermonkey
                GM_xmlhttpRequest({
                    method: "POST",
                    url: `${SERVER_URL}/download`,
                    headers: {
                        "Content-Type": "application/x-www-form-urlencoded"
                    },
                    data: `youtube_url=${encodeURIComponent(videoUrl)}`,
                    onload: function(response) {
                        const data = JSON.parse(response.responseText);
                        alert(`Download Status: ${data.message}`);
                        textSpan.textContent = 'Download';
                        downloadButton.style.backgroundColor = '#cc0000';
                        downloadButton.disabled = false;
                    },
                    onerror: function(response) {
                        alert(`Error connecting to local server or during download: ${response.statusText || 'Unknown error'}. Make sure the Python server is running.`);
                        console.error('GM_xmlhttpRequest error:', response);
                        textSpan.textContent = 'Download';
                        downloadButton.style.backgroundColor = '#cc0000';
                        downloadButton.disabled = false;
                    }
                });
            } catch (error) {
                alert(`An unexpected error occurred: ${error.message}`);
                console.error('Fetch error:', error);
                textSpan.textContent = 'Download';
                downloadButton.style.backgroundColor = '#cc0000';
                downloadButton.disabled = false;
            }
        });
    }

    // Use MutationObserver to detect when the YouTube UI is loaded or changes
    const observer = new MutationObserver((mutations, obs) => {
        // Attempt to add button on any DOM change, addButton handles duplicates and checks
        addButton();
    });

    observer.observe(document.body, {
        childList: true,
        subtree: true
    });

    // Listen for YouTube's internal navigation event (SPA navigation)
    window.addEventListener('yt-navigate-finish', addButton);

    // Fallback: Polling every 2 seconds to ensure button appears even if events are missed
    setInterval(addButton, 2000);

    // Also try to add the button on initial load
    if (document.readyState === 'complete' || document.readyState === 'interactive') {
        addButton();
    } else {
        window.addEventListener('load', addButton);
    }
})();
