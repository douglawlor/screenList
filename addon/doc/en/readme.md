# Screen List - NVDA Add-on

## Overview

Screen List is an NVDA add-on that gathers all UI elements from the current application window and displays them in a screen reader-friendly searchable list. When you select an item and activate it, the add-on navigates to that element and performs its default action.

## Usage

### Opening the Element List

Press **NVDA+Shift+F7** to open the Screen List dialog for the current application window.

### Dialog Controls

The dialog contains the following controls:

1. **Search field**: Type to filter elements by name or role. The list updates as you type.

2. **Elements list**: Shows all UI elements from the current window. Each element displays:
   - Indentation showing the element's depth in the UI hierarchy
   - The element's role (button, edit, list, etc.)
   - The element's name or label (if available)

3. **Activate button**: Activates the selected element (performs its default action)

4. **Move to element button**: Moves focus to the selected element without activating it. Useful for inspecting an element before deciding to interact with it.

5. **Close button**: Closes the dialog without taking action

### Keyboard Shortcuts

- **Tab**: Move between the search field, element list, and buttons
- **Arrow keys**: Navigate through the element list
- **Enter**: Activate the selected element
- **Escape**: Close the dialog

### What Elements Are Shown

The add-on collects all accessible UI elements from the current application window, including:
- Buttons
- Text fields and edit boxes
- Lists and list items
- Menus and menu items
- Checkboxes and radio buttons
- Links
- Static text and labels
- Toolbars and toolbar buttons
- And other accessible controls

Elements are shown in a hierarchical order matching the UI structure, with indentation indicating nesting depth.

## Tips

- Use the search field to quickly find specific elements by typing part of their name or role
- The element list can contain many items in complex applications - searching helps narrow down the results
- If an element cannot be activated, it may not support the default action

## Requirements

- NVDA 2023.1 or later

## License

This add-on is licensed under the GNU General Public License version 2 or later (GPL v2+).
