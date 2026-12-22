# Trainline Receipt Processor

Turn a folder of Trainline PDF receipts into consistently named copies for expense claims. The app uses the traveller’s folder name, departure date and total paid. It processes PDFs locally and leaves the originals in place.

[For users](#for-users) · [For developers](#for-developers)

## For users

### Download and run

**[Download ReceiptManager.exe for Windows (64-bit)](https://github.com/0zby/trainline-receipt-processor/releases/latest/download/ReceiptManager.exe)** · [View all releases](https://github.com/0zby/trainline-receipt-processor/releases)

Save `ReceiptManager.exe` and double-click it. You don’t need to install Python or run any commands. If you use the Releases page, choose **ReceiptManager.exe** under **Assets**. The source code archives are for developers.

### Process your receipts

1. Create a folder for one traveller. Use the name you want on the expense claim, such as `Alex Smith`.
2. Put that traveller’s original Trainline receipt PDFs directly inside the folder. Use receipts with selectable text, in English, with prices in pounds.
3. Open the app and click **Choose folder…**. Select `Alex Smith` and check the **Traveller** name shown on screen.
4. Click **Process receipts**. When the progress bar finishes, check any rows marked **Review**.
5. Click **Open output folder**. Check the names, dates and amounts against the original receipts before submitting the copies.

**Which folder should I select?** If a receipt is saved at `Documents\Expenses\Alex Smith\receipt.pdf`, choose `Alex Smith`. The app looks only at PDFs directly inside the selected folder. Repeat for each traveller.

### What the app creates

For a trip on 7 November 2026 with a £23.10 ticket and a £1.79 booking fee, the copy appears inside the traveller’s `output` folder as

**`Train ticket - Alex Smith (7.11.26) - 24.89.pdf`**

The date is the departure date in day.month.year format. The amount comes from the receipt’s **Total**, including fees. If two different PDFs would have the same name, the second gets a suffix such as `(2)`.

| Status | What it means |
| --- | --- |
| **Copied** | A new PDF was saved in `output`. |
| **Already present** | An identical copy was found under the expected name or a numbered variant. You can leave it there. |
| **Review** | The app couldn’t read or copy the receipt. Check **Output or reason** for details. |

**New copies** adds up only the files copied during this run. If you process the same folder twice, £0.00 on the second run is normal when all receipts are already present.

### Troubleshooting and updates

| Problem | What to do |
| --- | --- |
| No PDFs found | Choose the folder containing the PDF files themselves. Check that you haven’t selected the parent folder or `output`. |
| Missing total or departure date | Check for **Departing**, **Transaction date** and **Total**. Scans and screenshots need manual review. The app doesn’t perform OCR. |
| Folder access error | Use a folder where you can create files and subfolders. |
| A work computer blocks the app | Ask your IT team to review it. |

To update, close the app, download the [latest executable](https://github.com/0zby/trainline-receipt-processor/releases/latest/download/ReceiptManager.exe) and replace your old `ReceiptManager.exe`. Keep your receipt folders in place. Updates are manual.

## For developers

### Run from source

Install [Git](https://git-scm.com/downloads) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Use a Python installation with Tkinter support and a graphical desktop.

```bash
git clone https://github.com/0zby/trainline-receipt-processor.git
cd trainline-receipt-processor
uv sync --locked --dev
uv run python -m receipts_program.main
```

Run the remaining commands from the repository root. If you already have a checkout, use that directory and skip the clone.

| File | Responsibility |
| --- | --- |
| `src/receipts_program/main.py` | Tkinter interface, folder selection, file copying and results |
| `src/receipts_program/pdf_reader.py` | PDF text extraction, total and departure date parsing |
| `pyproject.toml` and `uv.lock` | Project configuration and locked dependencies |
| [`.github/workflows/build-windows.yml`](.github/workflows/build-windows.yml) | Windows build, launch check and release publishing |

### Make and commit an update

Start on an up-to-date `master` branch before editing.

```bash
git switch master
git pull --ff-only origin master
```

After editing, run the app locally. Try a normal receipt, a January journey bought in December, two different receipts with the same date and amount, and a PDF with missing details. Process the folder twice to check duplicate handling.

Keep real receipts, generated copies and personal data out of Git. Stage the files you changed and review the staged diff. This example assumes a change to the receipt parser.

```bash
uv run python -m receipts_program.main
git status --short
git add src/receipts_program/pdf_reader.py
git diff --cached
git commit -m "Handle January departures booked in December"
git push origin master
```

If you changed dependencies, stage both `pyproject.toml` and `uv.lock` before committing. For a documentation-only change, stage `README.md` and use a matching commit message.

### What GitHub Actions does

Open [Build Windows EXE](https://github.com/0zby/trainline-receipt-processor/actions/workflows/build-windows.yml) to follow a run or inspect a failed step.

| Trigger | Windows build and launch check | Publishes a GitHub Release |
| --- | --- | --- |
| Push to `master`, including a README update | Yes | No |
| Select **Run workflow** in Actions | Yes | No |
| Push a version tag such as `v1.0.1` | Yes, from the tagged commit | Yes, after the build succeeds |

The **build** job sets up 64-bit Python on Windows using `.python-version`, installs uv with pip, syncs locked dependencies and checks imports. PyInstaller creates a single windowed `ReceiptManager.exe`. The job waits up to 60 seconds for a responsive window with **Trainline** in its title. If you change the title, update the check too.

A successful build uploads **ReceiptManager-Windows-x64** under **Artifacts** for 30 days. Download and extract that ZIP to test the Windows build before publishing. The automated check verifies that the window opens. Receipt parsing and file copying still need testing.

The **release** job runs only on a matching tag push after a successful build. It downloads that run’s executable, verifies the tag exists and creates a release with generated notes and `ReceiptManager.exe` attached. A skipped release job is expected on ordinary pushes and manual runs.

### Publish a version

Choose an unused tag in the form `vMAJOR.MINOR.PATCH`. The workflow ignores tags such as `1.0.1` and `v1.0.1-beta`.

| Example | When to use it |
| --- | --- |
| `v1.0.0` | First stable release |
| `v1.0.1` | Bug fix |
| `v1.1.0` | New feature compatible with the existing workflow |
| `v2.0.0` | Breaking change, such as an incompatible filename convention |

Wait for the `master` build to pass. Check that the latest commit below matches the one you tested. A tag points to a specific commit. Later commits won’t change it.

```bash
git fetch origin --tags
git status --short
git log -1 --oneline
git tag --list 'v*' --sort=-version:refname
```

For example, to publish **v1.0.1**, replace the version in both commands if needed. Pushing the tag starts a fresh build and publishes automatically on success.

```bash
git tag -a v1.0.1 -m "Receipt Manager v1.0.1"
git push origin v1.0.1
```

The tag sets the GitHub release version. It doesn’t edit `pyproject.toml`. If you want the package version to match, update it and refresh `uv.lock` with `uv lock` before committing and tagging.

### Check the release

1. Open [Actions](https://github.com/0zby/trainline-receipt-processor/actions) and select the run for the tag. Check that **build** and **release** both passed.
2. Open [Releases](https://github.com/0zby/trainline-receipt-processor/releases) and confirm the version and executable under **Assets**. Edit the generated notes if users need more detail.
3. Test the [latest download link](https://github.com/0zby/trainline-receipt-processor/releases/latest/download/ReceiptManager.exe). Keep the asset name `ReceiptManager.exe` so this link continues to work across releases.

If a tag run fails because of a temporary runner or network issue, re-run the failed jobs from that tag’s Actions page. If the code or workflow needs a fix, commit it and publish a new patch version. Avoid moving a published tag.
