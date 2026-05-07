# Lex V2 Batch Query Utility

## Table of Contents

* [Overview](#overview)
* [Features](#features)
* [Requirements](#requirements)
* [Installation](#installation)
* [Configuration](#configuration)
* [Configuration Reference](#configuration-reference)
* [Usage](#usage)
* [Output](#output)
* [Security Notes](#security-notes)
* [License](#license)
* [Disclaimer](#disclaimer)

## Overview

This project contains a desktop application that runs on Windows or UNIX-based (macOS/Linux) systems with a desktop environment. Authentication is handled using a Cognito Identity Pool, whereby the utility obtains a temporary API token authorized to communicate with a Lex V2 bot. Within the application, you select an input CSV file and and output destination to log the results to.

---

## Features

* Automatic API token generation and use based on Cognito Identity Pool 
* Environment variable support in the configuration file
* Adjustable multithreading for faster query resolution
* Optional result output parameters for debugging
* Configurable default input and output file paths
* Minimalistic, easy to use GUI
* Ability to configure and select from multiple bots within the same configuration file
* Support for plain text and HTML markdown responses

---

## Requirements

* Python 3.10+
* Dependencies listed in `pyproject.toml`
* Internet access
* Cognito Identity Pool configured to provide public user access via temporary credentials
* Lex V2 bot configured with an intent to respond to user queries

---

## Installation

### 1. Get the Code

Clone the repository:

```bash
git clone https://github.com/sneff91/lex-batch-query.git
cd lex-batch-query
```

Alternatively, you can download the repository as a ZIP file from GitHub and extract it.

### 2. Install Dependencies

### Option 1: Using uv (recommended)

```bash
uv sync
```

### Option 2: Using pip

```bash
pip install .
```

---

## Configuration

Copy the `config.example.ini` example configuration file to `config.ini`:

```bash
cp config.example.ini config.ini
```

Edit `config.ini` with your Cognito and configure information for at least one Lex V2 bot. Values can instead be referenced using environment variables if desired. All Lex bot configurations must reside in their own section with the section name beginning with "lexbot". Example:

  ```config.ini
  [lexbot_example-dev]
  NAME = SALES (DEV)
  REGION = us-east-1
  IDENTITY_POOL_ID = us-east-1:ml2ph55f-45e2-6ac5-a187-be575de761e7
  BOT_ID = 8BU2MH0FUI
  BOT_ALIAS_ID = YP3FKS9NC5
  LOCALE = en_US
  ```

  ```config.ini
  [lexbot_example-prod]
  NAME = SALES (PROD)
  REGION = us-east-1
  IDENTITY_POOL_ID = us-east-1:d95a2a72-9a85-4da6-8480-184491a08535
  BOT_ID = 6P5VI3KE2Z
  BOT_ALIAS_ID = Y0RY73SC1A
  LOCALE = en_US
  ```

---

## Configuration Reference

### Global Settings

| Setting | Description | Data Type | Default Value |
| - | - | - | - |
| FILE_INPUT_PATH | Default window to open to when browsing for an input file. File path can begin with a '.' to reference the app's local directory | String | <application's local directory> |
| FILE_OUTPUT_PATH | Default window to open to when browsing for an output file. File path can begin with a '.' to reference the app's local directory | String | <application's local directory> |
| MAX_THREADS | Max threads to use when resolving queries. NOTE: If your queries rely on chat history, this MUST be 1 to ensure the same session is used for consecutive queries | Integer | 32 |
| INCLUDE_QUERY_TIME | Include the elapsed time in the output file for resolution of each query | Boolean | true |
| PREFER_MARKDOWN | Prefer Lex responses containing markdown over plain text | Boolean | true |
| INCLUDE_QNABOT_QID | Include QnABot QID for responses matching static Q&A bank queries (For QnABot implementations only) | Boolean | false |
| INCLUDE_SESSION_ID | Include Lex session ID used for each query | Boolean | true |

---

### Input File Structure

The format of the input CSV file used MUST contain "Query" in the first row (the header). All desired queries must then be entered on rows immediately below:

![Input file sample](img/input_file_sample.png)

---

## Usage

### Launch the Application:

#### Option 1: Using uv (recommended)

Run the application directly:

```bash
uv run python batch_query.py
```

#### Option 2: Using standard Python

Activate your virtual environment (if being used), then run:

```bash
python batch_query.py
```

**Note**: *Depending on your system, you may need to use `python3` or `py` instead of `python`.*


#### Option 3: Launching via file explorer window (no virtual environment)

If you are NOT using a virtual environment and have installed the dependencies to your default/global Python installation, you may double click batch_query.py directly to launch it using your default Python interpreter so long as your OS is configured to launch files with .py extensions using Python by default.

This method relies on using the default/global Python installation and is not recommended.

### Application Setup

Using the application is very straight forward.

1. From the **Select Lex bot** dropdown, select the Lex bot configuration that you set up in the config.ini file.
2. Enter the file path of, or click **Browse...** to browse for your CSV input file to resolve queries for.
3. Enter the file path of, or click **Browse...** to browse for the CSV destination output file to save the query results to.

![Application setup sample](img/application_setup_sample.png)

4. Click **Run**.
5. Once the queries have been resolved, a confirmation notice will be displayed including the run time:

![Query complete](img/completed_sample.png)

---

## Output

Results will be logged to the output destination file specified:

![Results](img/results_sample.png)

---

## Security Notes

* Do **not** commit `config.ini` to Git

---

## License

MIT License — see LICENSE file for details.

---

## Disclaimer

This tool is not affiliated with or endorsed by AWS. Use at your own risk.
