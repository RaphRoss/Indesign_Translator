# InDesign Translator — OpenAI-Compatible Edition

Translate Adobe InDesign IDML documents through an OpenAI-compatible Chat Completions API. This edition adds configurable API endpoints, Simplified Chinese, batched translation, and resumable progress to the original Tkinter application.

Based on the original project by RaphRoss. [Original repository](https://github.com/RaphRoss/Indesign_Translator)

## Changes from the original

| Area | Original version | This edition |
| --- | --- | --- |
| Translation provider | DeepL API | OpenAI-compatible Chat Completions API |
| Configuration | DeepL API key | API key, custom API URL, and model name |
| Languages | English, German, Spanish, French | Adds Simplified Chinese as a source and target language |
| Requests | Individual text nodes | Groups text nodes across Stories into batches |
| Translation mapping | Individual responses | Integer IDs and validated JSON responses |
| Recovery | No saved batch progress | Automatic timeout retries and local checkpoints |
| Glossary | DeepL glossary | Excel terminology supplied in the model prompt |
| Defaults | French interface and source language | English interface and EN source language |
| Target language selection | Overlapping checkboxes | Aligned, multi-select checkboxes |
| Notify Users | Unavailable option displayed | Removed |
| Source language | Could remain FR in translation logs | Selected language passed to the request and log |
| Saved settings | DeepL key file | JSON configuration outside the project directory |

## Requirements

- Windows is the primary supported platform. The application uses Windows-specific file-opening and icon behavior.
- Python 3.12 or later with Tkinter. The inherited dependency installer uses Python 3.12+ f-string syntax.
- An API key and access to a model supporting the Chat Completions message format and reliable JSON output.
- An `.idml` document exported from InDesign.

The application checks for dependencies at startup and attempts to install missing packages with pip. The third-party packages are Pillow, requests, pandas, and openpyxl.

## Installation and startup

1. Download or clone this modified edition and extract the entire project folder, including its `img` assets and `batch_translation.py`.
2. Open that folder in VS Code or a terminal.
3. Install dependencies manually if necessary.

   ```powershell
   python -m pip install Pillow requests pandas openpyxl
   ```

4. Start the application from the project directory.

   ```powershell
   python main.py
   ```

On Windows, `py main.py` can be used when the Python launcher is available.

Cloning the upstream repository provides its DeepL implementation. Use the modified files from this edition to obtain the features documented here.

## API configuration

Enter the following fields in the application and click **Save Key** to save all three settings.

| Field | Purpose | Example |
| --- | --- | --- |
| API Key | Credential issued by your API provider | Your own API key |
| API URL | Provider's Chat Completions base URL | `https://api.openai.com/v1` |
| Model | Exact model identifier supported by the provider | `gpt-4o-mini` |

The default URL is `https://api.openai.com/v1` and the default model is `gpt-4o-mini`. Availability depends on your provider and account.

A custom base URL such as `https://your-provider.example/v1` is supported. The program appends `/chat/completions` unless the URL already ends with that path. Requests use Bearer authentication and the `model` and `messages` fields.

## Translating documents

1. Export your InDesign document as IDML.
2. Click **Browse Directory**, select the folder containing your IDML documents, and confirm the files to translate.
3. Select the source language.
4. Select one or more target languages. Each target receives a separate output file.
5. Optionally load an Excel glossary.
6. Click **Translate**. Follow progress in the application and batch details in the terminal.

| Source code | Language | Target selection |
| --- | --- | --- |
| EN | English | English, requested as EN-US |
| DE | German | German |
| ES | Spanish | Spanish |
| FR | French | French |
| ZH | Simplified Chinese | Chinese (Simplified) |

English is selected as the source language at startup. The interface supports English and French and opens in English. Choose the correct source language before translating.

### Output location

Translated files are created beside the source document under a dated directory.

```text
Source folder/
├── document.idml
└── Traduction/
    └── YEAR/
        └── MONTH/
            └── DAY/
                └── document_ZH_TIMESTAMP.idml
```

The application reads the source archive and builds a separate translated IDML file. Completed output is published after the archive has been written successfully.

## Batched translation and automatic write-back

The application gathers non-empty `Content` text nodes from the IDML archive's `Stories` XML files. Each node receives an integer ID. Nodes from multiple Stories can share a batch.

Default grouping limits are 40 items and approximately 4,000 characters of input JSON per request. A single item exceeding that character budget is sent on its own. These limits exclude the prompt, glossary, and output. They measure characters rather than model tokens.

The API is instructed to return a JSON array containing the same IDs and translated text. For example, a returned batch might contain the following.

```json
[
  {"id": 1, "text": "Translated heading"},
  {"id": 2, "text": "Translated paragraph"}
]
```

The program validates the IDs, checks for missing or duplicate entries, and rejects empty translations and invalid XML characters. Response order can vary because write-back uses IDs. Surrounding whitespace in the original text nodes is preserved.

When a response fails validation, the batch is split into two smaller requests and retried recursively. An invalid single-item response stops the current document. Successful batches are retained for recovery.

The limits can be adjusted through `MAX_ITEMS` and `MAX_CHARS` in `batch_translation.py`.

## Timeout retries and resumable progress

Requests use a 10-second connection timeout and a 90-second read timeout. Request timeouts and HTTP 408 or 504 responses trigger up to two retries of the current request, with waits of 2 seconds and 5 seconds.

If all attempts time out, the application displays an error and retains completed batch checkpoints. Click **Translate** again with the same document and settings to resume. Checkpoints also survive closing and restarting the application.

Checkpoint matching includes the source file's absolute path, size, modification time, source language, target language, API URL, model, glossary terms, and batch content. Keep these settings and the document location consistent when resuming. Moving or editing the source file creates a different checkpoint identity. You can update the API key without changing the checkpoint identity.

A checkpoint is saved after a complete top-level batch succeeds. If a batch was split for validation retries and then interrupted, that unfinished top-level batch is requested again.

Click **Stop** to stop further processing. A request already in progress finishes or reaches its timeout before cancellation takes effect. Completed checkpoints remain available. After a translated IDML file has been successfully created, its used checkpoints are removed.

## Excel glossary

Create an `.xlsx` file with columns named `Source` and `Target`.

| Source | Target |
| --- | --- |
| customer support | 客户支持 |
| user guide | 用户指南 |
| product name | 产品名称 |

Click **Browse Glossary** and select the file. Rows with missing values are skipped. The terms are included in the translation prompt for each request. Terminology adherence depends on the model's response, so review important terms in the finished document.

The file picker also accepts `.xls`. Reading that older format may require the optional `xlrd` package.

```powershell
python -m pip install xlrd
```

For multiple target languages, the selected glossary is included in every target's requests. Prepare terminology suitable for the target language you are translating.

## Local settings and checkpoints

### Saved API configuration

Clicking **Save Key** writes the API key, API URL, and model to the following Windows path.

```text
%USERPROFILE%\Documents\indesign_translator_api.json
```

The file stores the key in plain text. Protect it when sharing files or backing up your computer. The program saves configuration separately from the project directory.

### Translation checkpoints

On Windows, completed batch translations are saved under the following directory.

```text
%LOCALAPPDATA%\IndesignTranslator\checkpoints\
```

Checkpoint files contain translated document text and use hashed filenames and subdirectories. The checkpoint writer saves translation IDs and text. If `LOCALAPPDATA` is unavailable, the program uses `~/.cache/IndesignTranslator/checkpoints/`.

### Sharing the project

A ZIP containing only the project directory includes its Python files and assets. Saved credentials and checkpoints live at the locations above. Check for configuration files, manually embedded keys, and private documents you may have copied into the project before sharing it.

Translation text and the selected glossary are sent to the configured API provider during translation.

## Troubleshooting

| Symptom | Suggested action |
| --- | --- |
| HTTP 401 | Check the API key and provider permissions. |
| HTTP 404 | Check the API URL and model name. |
| HTTP 429 | Check provider balance, limits, and rate restrictions. Automatic retries currently cover timeouts and HTTP 408/504. |
| Repeated read timeouts | Check the provider's availability. Resume with the same settings to reuse completed checkpoints. |
| Invalid translation JSON | The application automatically retries smaller batches. If a single item continues to fail, use a model with reliable JSON output. |
| Progress starts again at the beginning | Watch for `Resumed batch` messages. Saved batches are read in order before the next unfinished batch is requested. |
| Chinese text has missing glyphs | Select a font with Chinese glyph support in InDesign. |
| Text overflows its frame | Adjust the layout in InDesign after reviewing the translation. |

## Current scope

Translation covers non-empty `Content` nodes in `Stories/*.xml`. Individual style-run fragments retain separate IDs, with neighboring items supplied as context within each batch. Review sentence flow across style changes, terminology, typography, and text-frame overflow in InDesign after translation.

The application processes batches sequentially. Large documents, long individual text nodes, and large glossaries can increase request time and model context requirements.

## Project files

| File or directory | Responsibility |
| --- | --- |
| `main.py` | Tkinter interface, document selection, text extraction, progress, and IDML output |
| `batch_translation.py` | API requests, batch grouping, JSON validation, timeout retries, and checkpoints |
| `utils.py` | Dependency checks and API configuration storage |
| `translations.py` | English and French interface strings |
| `img/` | Application icons and interface images |

## Attribution and license

This edition builds on RaphRoss's InDesign Translator. The upstream README identifies the project as MIT-licensed. Retain the upstream copyright and license notices when distributing the modified application. [Upstream project](https://github.com/RaphRoss/Indesign_Translator)
