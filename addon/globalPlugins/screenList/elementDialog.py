# Element List Dialog for Screen List add-on

import wx
import addonHandler
import api
import ui

addonHandler.initTranslation()


class ElementListDialog(wx.Dialog):
    """Dialog displaying a searchable list of UI elements."""

    def __init__(self, parent, elements):
        """Initialize the element list dialog.

        Args:
            parent: Parent window (can be None)
            elements: List of element dictionaries
        """
        super().__init__(
            parent,
            # Translators: Title of the element list dialog
            title=_("Screen List - UI Elements"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )

        self.allElements = elements
        self.filteredElements = elements[:]

        self._createControls()
        self._bindEvents()
        self._updateList()

        # Set initial size and center
        self.SetSize((500, 400))
        self.CenterOnScreen()

        # Focus the search field
        self.searchField.SetFocus()

    def _createControls(self):
        """Create the dialog controls."""
        mainSizer = wx.BoxSizer(wx.VERTICAL)
        padding = 10

        # Search field
        # Translators: Label for the search field in the element list dialog
        searchLabel = wx.StaticText(self, label=_("&Search:"))
        self.searchField = wx.TextCtrl(self)

        # Translators: Button to clear the search field
        self.clearButton = wx.Button(self, label=_("C&lear"))

        searchSizer = wx.BoxSizer(wx.HORIZONTAL)
        searchSizer.Add(searchLabel, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 5)
        searchSizer.Add(self.searchField, 1, wx.EXPAND | wx.RIGHT, 5)
        searchSizer.Add(self.clearButton, 0)
        mainSizer.Add(searchSizer, 0, wx.EXPAND | wx.ALL, padding)

        # Element list
        # Translators: Label for the elements listbox
        listLabel = wx.StaticText(self, label=_("&Elements:"))
        self.elementList = wx.ListBox(self, style=wx.LB_SINGLE)

        mainSizer.Add(listLabel, 0, wx.LEFT | wx.RIGHT, padding)
        mainSizer.Add(self.elementList, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, padding)

        # Buttons
        buttonSizer = wx.BoxSizer(wx.HORIZONTAL)
        # Translators: Button to activate the selected element
        self.activateButton = wx.Button(self, wx.ID_OK, _("&Activate"))
        # Translators: Button to move focus to the selected element without activating it
        self.moveButton = wx.Button(self, label=_("&Move to element"))
        # Translators: Button to close the dialog
        self.closeButton = wx.Button(self, wx.ID_CANCEL, _("&Close"))

        buttonSizer.Add(self.activateButton, 0, wx.RIGHT, 5)
        buttonSizer.Add(self.moveButton, 0, wx.RIGHT, 5)
        buttonSizer.Add(self.closeButton, 0)
        mainSizer.Add(buttonSizer, 0, wx.ALIGN_RIGHT | wx.ALL, padding)

        self.SetSizer(mainSizer)

        # Set Activate as default button
        self.activateButton.SetDefault()

    def _bindEvents(self):
        """Bind event handlers."""
        self.searchField.Bind(wx.EVT_TEXT, self._onSearchChange)
        self.clearButton.Bind(wx.EVT_BUTTON, self._onClear)
        self.elementList.Bind(wx.EVT_LISTBOX_DCLICK, self._onActivate)
        self.activateButton.Bind(wx.EVT_BUTTON, self._onActivate)
        self.moveButton.Bind(wx.EVT_BUTTON, self._onMove)
        self.closeButton.Bind(wx.EVT_BUTTON, self._onClose)
        self.Bind(wx.EVT_CHAR_HOOK, self._onKeyPress)

    def _formatElement(self, element):
        """Format an element for display in the list.

        Args:
            element: Element dictionary

        Returns:
            Formatted string for display
        """
        indent = "  " * element["depth"]
        name = element["name"]
        role = element["role"]

        if name:
            return f"{indent}{name} {role}"
        else:
            return f"{indent}{role}"

    def _updateList(self):
        """Update the list with filtered elements."""
        self.elementList.Clear()

        for element in self.filteredElements:
            displayText = self._formatElement(element)
            self.elementList.Append(displayText)

        # Select first item if list is not empty
        if self.filteredElements:
            self.elementList.SetSelection(0)

    def _onSearchChange(self, event):
        """Handle search field text changes."""
        query = self.searchField.GetValue().lower().strip()

        if not query:
            self.filteredElements = self.allElements[:]
        else:
            self.filteredElements = [
                e for e in self.allElements
                if query in e["name"].lower() or query in e["role"].lower()
            ]

        self._updateList()

        # Announce the first matching element
        if self.filteredElements:
            firstElement = self._formatElement(self.filteredElements[0])
            ui.message(firstElement)
        elif query:
            # Translators: Announced when search finds no matching elements
            ui.message(_("No results"))

    def _onClear(self, event):
        """Clear the search field and reset the list."""
        self.searchField.SetValue("")
        self.searchField.SetFocus()

    def _onActivate(self, event):
        """Handle element activation."""
        selection = self.elementList.GetSelection()

        if selection == wx.NOT_FOUND or not self.filteredElements:
            # Translators: Announced when no element is selected in the list
            ui.message(_("No element selected"))
            return

        element = self.filteredElements[selection]

        # Close the dialog first
        self.EndModal(wx.ID_OK)

        # Activate — handle both NVDAObject (fallback path) and UIA element (fast path)
        try:
            if "object" in element:
                # NVDAObject from recursiveDescendants fallback
                obj = element["object"]
                api.setNavigatorObject(obj)
                obj.doAction()
            elif "uiaElement" in element:
                # UIA element from FindAllBuildCache fast path
                uiaElement = element["uiaElement"]
                try:
                    import UIAHandler
                    from comInterfaces import UIAutomationClient as UIA
                    # Try Invoke pattern first (buttons, links, menu items)
                    invokePattern = uiaElement.getCurrentPattern(UIA.UIA_InvokePatternId)
                    if invokePattern:
                        invokePattern.QueryInterface(UIA.IUIAutomationInvokePattern).Invoke()
                    else:
                        # Try Toggle pattern (checkboxes, toggle buttons)
                        togglePattern = uiaElement.getCurrentPattern(UIA.UIA_TogglePatternId)
                        if togglePattern:
                            togglePattern.QueryInterface(UIA.IUIAutomationTogglePattern).Toggle()
                        else:
                            # Try SelectionItem pattern (list items, tabs, tree items)
                            selectPattern = uiaElement.getCurrentPattern(UIA.UIA_SelectionItemPatternId)
                            if selectPattern:
                                selectPattern.QueryInterface(UIA.IUIAutomationSelectionItemPattern).Select()
                            else:
                                # Last resort: set focus
                                uiaElement.setFocus()
                except Exception as e:
                    # Translators: Error message when element activation fails
                    ui.message(_("Could not activate element: {error}").format(error=e))
        except Exception as e:
            # Translators: Error message when element activation fails
            ui.message(_("Could not activate element: {error}").format(error=e))

    def _onMove(self, event):
        """Handle move to element — navigate to element without activating it."""
        selection = self.elementList.GetSelection()

        if selection == wx.NOT_FOUND or not self.filteredElements:
            # Translators: Announced when no element is selected in the list
            ui.message(_("No element selected"))
            return

        element = self.filteredElements[selection]

        # Close the dialog first
        self.EndModal(wx.ID_OK)

        try:
            if "object" in element:
                obj = element["object"]
                api.setNavigatorObject(obj)
                try:
                    obj.setFocus()
                except Exception:
                    pass
                ui.message(f"{element['name']} {element['role']}")
            elif "uiaElement" in element:
                uiaElement = element["uiaElement"]
                try:
                    uiaElement.setFocus()
                except Exception:
                    pass
                ui.message(f"{element['name']} {element['role']}")
        except Exception as e:
            # Translators: Error message when moving to an element fails
            ui.message(_("Could not move to element: {error}").format(error=e))

    def _onClose(self, event):
        """Handle close button."""
        self.EndModal(wx.ID_CANCEL)

    def _onKeyPress(self, event):
        """Handle key presses for navigation."""
        keyCode = event.GetKeyCode()

        if keyCode == wx.WXK_ESCAPE:
            self.EndModal(wx.ID_CANCEL)
        elif keyCode == wx.WXK_RETURN:
            # Enter activates the selected element
            if self.elementList.HasFocus() or self.searchField.HasFocus():
                self._onActivate(None)
        else:
            event.Skip()
