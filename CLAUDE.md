# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Screen List is an NVDA (NonVisual Desktop Access) screen reader add-on written in Python. It collects all interactive UI elements from the current application window and displays them in a searchable wxPython dialog. Users can then activate or move to any element.

## Build

```bash
python build.py
```

This zips the `addon/` directory into `screenList-1.0.nvda-addon`. To install, open the resulting `.nvda-addon` file with NVDA running.

There are no tests, linting, or dependency install steps. The add-on runs inside the NVDA process which provides all imports (`api`, `ui`, `controlTypes`, `globalPluginHandler`, `UIAHandler`, wxPython, etc.).

## Architecture

The add-on has two source files:

- **`addon/globalPlugins/screenList/__init__.py`** — Global plugin entry point. Registers the `NVDA+Shift+F7` gesture. Collects elements via two strategies:
  1. **UIA fast path** (`_collectElementsViaUIA`): Single cross-process `FindAllBuildCache` call using Windows UI Automation COM interfaces. Returns elements with a `uiaElement` key.
  2. **Fallback path** (`_collectElementsFallback`): Iterates NVDA's `recursiveDescendants` object tree. Returns elements with an `object` key (NVDAObject).

- **`addon/globalPlugins/screenList/elementDialog.py`** — wxPython `ElementListDialog`. Provides search filtering, element list, and three action buttons (Activate, Move to element, Close).

### Element data shape

Each element is a dict with keys: `name`, `role`, `depth`, and either `uiaElement` (UIA path) or `object` (fallback path). The dialog must handle both variants when activating or moving to elements.

### Key distinction: Activate vs Move

- **Activate** triggers the element's action (Invoke/Toggle/Select patterns for UIA, `doAction()` for NVDAObject).
- **Move** sets focus to the element without triggering its action (`setFocus()` only).

## NVDA Add-on Conventions

- `addon/manifest.ini` defines metadata, version, and NVDA compatibility range.
- Global plugins go in `addon/globalPlugins/` and subclass `globalPluginHandler.GlobalPlugin`.
- User-facing docs go in `addon/doc/en/readme.md`.
- Keyboard gestures use NVDA's `@script` decorator with `gesture="kb:..."` syntax.
- UI work must be dispatched to the main thread via `wx.CallAfter()`.
