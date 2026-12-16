# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from PySide6.QtWidgets import QMessageBox

from tagstudio.i18n.translations import Translations


def confirm(title: str, prompt: str, confirm_text: str) -> bool:
    """Ask for user confirmation through a message box."""
    message_box = QMessageBox(QMessageBox.Icon.Warning, title, prompt)
    cancel_button = message_box.addButton(
        Translations["generic.cancel_alt"], QMessageBox.ButtonRole.RejectRole
    )
    confirm_button = message_box.addButton(confirm_text, QMessageBox.ButtonRole.AcceptRole)
    message_box.setEscapeButton(cancel_button)
    message_box.setDefaultButton(cancel_button)
    message_box.exec()
    return message_box.clickedButton() == confirm_button
