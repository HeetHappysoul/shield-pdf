# Privacy

## What Shield does

**Shield runs fully on your computer.** Scanning a file needs no upload, no account and
no AI service. A test blocks the internet and then scans a file, to prove that it works.

- The web page only listens on your own computer (address `127.0.0.1`).
- Other websites can't send files to it or read its answers.
- An uploaded file is kept in a temporary folder during the scan, then deleted.
- Each file is read in a separate process with a time limit.

The public demo is different: it runs on a server. Don't upload private files there.

Some commands for rebuilding our results do use the internet. `routes` sends ten made-up
specimens to Google Gemini. `real-scans` downloads public documents. You never need them
to scan a file.

## Four ways to protect a document, and what each one really does

| Way | What it does | What it doesn't do |
|---|---|---|
| **Local processing** | The file never leaves your computer. Shield works this way | It doesn't help once you give the file to a cloud AI |
| **Masking** | Private details are replaced before sending, for example a PAN becomes `[PAN]`. This is how you hide something **from an AI** | It can miss a detail, and the AI can't use what was removed |
| **TEE** (Trusted Execution Environment) | A locked area inside a computer's hardware. It can hide data from the cloud company that runs the machine | The AI model inside it still reads your data |
| **Homomorphic encryption** | Works on data that stays encrypted the whole time | Still far too slow for normal chat with large models |

Shield uses only the first one. It doesn't encrypt your files, and it doesn't stop an AI
from reading a file that you give to it later.

A possible next step is a "safe copy" button that masks PAN, GSTIN, phone, email and
account numbers. It isn't built.
