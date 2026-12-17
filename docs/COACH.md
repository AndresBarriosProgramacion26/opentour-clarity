# Draft coach for desktop Chrome

Run `python tools/extension.py` from the project root. Open chrome://extensions, enable developer mode, choose **Load unpacked**, and select **dist/coach**. The same command creates dist/coach.zip for local distribution. This is an unpacked extension, not a store listing.

Open Google Docs or Microsoft Word Online and click the extension icon. Paste a draft into the side panel, or right-click a browser-visible selection and choose **Check selection in Clarity**. Some editors intercept the context menu or draw selections on a canvas. In those cases copy and paste. The coach does not read your entire document automatically or edit the original.

Add a reference and run similarity. English checks look for repeated words, a few agreement and spelling patterns, long sentences and missing citation cues. They run on the panel text. They cannot verify bibliographic correctness. Review citations at the original source.

This panel uses Chrome sidePanel and contextMenus permissions. It has no blanket site-reading permission. It does not connect to the private Python service. Use the separate local app for document metadata, private library and model features. Do not paste sensitive material into an untrusted computer.
