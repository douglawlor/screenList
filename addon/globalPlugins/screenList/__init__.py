# Screen List - NVDA Add-on
# Displays all interactive UI elements from the current application window in a searchable list

import globalPluginHandler
import addonHandler
import api
import ui
import controlTypes
from controlTypes import Role
from scriptHandler import script
from .elementDialog import ElementListDialog
import wx
import gui

addonHandler.initTranslation()

# Roles representing interactive controls for the recursiveDescendants fallback
INTERACTIVE_ROLES = frozenset({
    Role.BUTTON,
    Role.CHECKBOX,
    Role.RADIOBUTTON,
    Role.LINK,
    Role.MENUITEM,
    Role.CHECKMENUITEM,
    Role.RADIOMENUITEM,
    Role.COMBOBOX,
    Role.EDITABLETEXT,
    Role.TAB,
    Role.SLIDER,
    Role.SPINBUTTON,
    Role.TOGGLEBUTTON,
    Role.TREEVIEWITEM,
    Role.LISTITEM,
    Role.TABLECELL,
    Role.MENUBAR,
    Role.POPUPMENU,
    Role.TOOLBAR,
    Role.MENU,
    Role.SPLITBUTTON,
    Role.DROPDOWNBUTTON,
    Role.DROPLIST,
})


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    """Global plugin that provides a screen element list viewer."""

    def __init__(self):
        super().__init__()

    @script(
        # Translators: Description shown in NVDA's input gestures dialog
        description=_("Show list of all interactive UI elements in the current application window"),
        gesture="kb:NVDA+shift+f7",
        # Translators: Category name in NVDA's input gestures dialog
        category=_("Screen List")
    )
    def script_showElementList(self, gesture):
        """Collect all interactive UI elements and display them in a dialog."""
        foregroundObj = api.getForegroundObject()
        if not foregroundObj:
            # Translators: Reported when no foreground window is found
            ui.message(_("No application window found"))
            return

        # Try fast UIA path first, fall back to recursiveDescendants
        elements = self._collectElementsViaUIA(foregroundObj)
        if elements is None:
            elements = self._collectElementsFallback(foregroundObj)

        if not elements:
            # Translators: Reported when no interactive elements are found in the window
            ui.message(_("No interactive elements found"))
            return

        wx.CallAfter(self._showDialog, elements)

    def _collectElementsViaUIA(self, foregroundObj):
        """Collect interactive elements using UIA FindAllBuildCache.

        Uses a single cross-process call to find all matching elements
        and fetch their properties. This is the same approach NVDA uses
        internally for its Elements List (NVDA+F7).

        Returns a list of element dicts, or None if UIA is not available.
        """
        try:
            import UIAHandler
            from comInterfaces import UIAutomationClient as UIA
        except ImportError:
            return None

        if not UIAHandler.handler:
            return None

        clientObject = UIAHandler.handler.clientObject

        # Get UIA root element — try the object's UIAElement first,
        # then fall back to elementFromHandle
        rootElement = None
        if hasattr(foregroundObj, 'UIAElement'):
            rootElement = foregroundObj.UIAElement
        else:
            try:
                hwnd = foregroundObj.windowHandle
                if hwnd:
                    rootElement = clientObject.elementFromHandle(hwnd)
            except Exception:
                pass

        if not rootElement:
            return None

        # UIA control type IDs for interactive elements
        interactiveControlTypes = [
            UIA.UIA_ButtonControlTypeId,
            UIA.UIA_CheckBoxControlTypeId,
            UIA.UIA_ComboBoxControlTypeId,
            UIA.UIA_EditControlTypeId,
            UIA.UIA_HyperlinkControlTypeId,
            UIA.UIA_ListItemControlTypeId,
            UIA.UIA_MenuBarControlTypeId,
            UIA.UIA_MenuItemControlTypeId,
            UIA.UIA_RadioButtonControlTypeId,
            UIA.UIA_SliderControlTypeId,
            UIA.UIA_SpinnerControlTypeId,
            UIA.UIA_SplitButtonControlTypeId,
            UIA.UIA_TabItemControlTypeId,
            UIA.UIA_ToolBarControlTypeId,
            UIA.UIA_TreeItemControlTypeId,
        ]

        # Map UIA control type IDs to friendly role labels
        controlTypeLabels = {
            UIA.UIA_ButtonControlTypeId: "button",
            UIA.UIA_CheckBoxControlTypeId: "check box",
            UIA.UIA_ComboBoxControlTypeId: "combo box",
            UIA.UIA_EditControlTypeId: "editable text",
            UIA.UIA_HyperlinkControlTypeId: "link",
            UIA.UIA_ListItemControlTypeId: "list item",
            UIA.UIA_MenuBarControlTypeId: "menu bar",
            UIA.UIA_MenuItemControlTypeId: "menu item",
            UIA.UIA_RadioButtonControlTypeId: "radio button",
            UIA.UIA_SliderControlTypeId: "slider",
            UIA.UIA_SpinnerControlTypeId: "spin button",
            UIA.UIA_SplitButtonControlTypeId: "split button",
            UIA.UIA_TabItemControlTypeId: "tab",
            UIA.UIA_ToolBarControlTypeId: "tool bar",
            UIA.UIA_TreeItemControlTypeId: "tree view item",
        }

        try:
            # Build OR condition across all interactive control types
            conditions = []
            for ctrlType in interactiveControlTypes:
                cond = clientObject.createPropertyCondition(
                    UIA.UIA_ControlTypePropertyId,
                    ctrlType
                )
                conditions.append(cond)

            orCondition = conditions[0]
            for cond in conditions[1:]:
                orCondition = clientObject.createOrCondition(orCondition, cond)

            # Create cache request for properties we need
            cacheRequest = clientObject.createCacheRequest()
            cacheRequest.addProperty(UIA.UIA_NamePropertyId)
            cacheRequest.addProperty(UIA.UIA_ControlTypePropertyId)

            # Single call: find all matching elements + cache their properties
            elementArray = rootElement.findAllBuildCache(
                UIA.TreeScope_Descendants,
                orCondition,
                cacheRequest
            )

            if not elementArray:
                return []

            elements = []
            maxElements = 1000

            for i in range(elementArray.length):
                if len(elements) >= maxElements:
                    break

                uiaElement = elementArray.getElement(i)
                name = uiaElement.getCachedPropertyValue(UIA.UIA_NamePropertyId)
                ctrlType = uiaElement.getCachedPropertyValue(UIA.UIA_ControlTypePropertyId)

                if not name:
                    continue

                roleText = controlTypeLabels.get(ctrlType, "unknown")

                elements.append({
                    "name": str(name),
                    "role": roleText,
                    "depth": 0,
                    "uiaElement": uiaElement,
                })

            return elements

        except Exception:
            return None

    def _collectElementsFallback(self, foregroundObj):
        """Fallback: collect elements using recursiveDescendants for non-UIA windows."""
        elements = []
        maxElements = 1000
        interactiveRoles = INTERACTIVE_ROLES
        roleLabels = controlTypes.role._roleLabels

        for obj in foregroundObj.recursiveDescendants:
            if len(elements) >= maxElements:
                break
            try:
                role = obj.role

                if role not in interactiveRoles:
                    continue

                name = obj.name
                if not name:
                    continue

                elements.append({
                    "name": name,
                    "role": roleLabels.get(role, str(role)),
                    "roleEnum": role,
                    "depth": 0,
                    "object": obj
                })
            except Exception:
                pass

        return elements

    def _showDialog(self, elements):
        """Show the element list dialog on the main GUI thread."""
        dialog = ElementListDialog(gui.mainFrame, elements)
        dialog.Raise()
        dialog.ShowModal()
        dialog.Destroy()
