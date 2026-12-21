# SPDX-FileCopyrightText: (c) TagStudio Contributors
# SPDX-License-Identifier: GPL-3.0-only


from collections.abc import Callable

from PySide6.QtCore import Qt, QThreadPool
from PySide6.QtWidgets import QProgressDialog, QVBoxLayout, QWidget

from tagstudio.qt.utils.custom_runnable import CustomRunnable
from tagstudio.qt.utils.function_iterator import FunctionIterator
from tagstudio.qt.views.styles.stylesheets import set_tabular_numbers


# TODO: Split to use MVC guidelines.
class ProgressWidget(QWidget):
    """Prebuilt thread-safe progress bar widget."""

    def __init__(
        self,
        *,
        window_title: str = "",
        label_text: str = "",
        cancel_button_text: str | None,
        minimum: int,
        maximum: int,
    ):
        super().__init__()
        self.root = QVBoxLayout(self)
        self.pb = QProgressDialog(
            label_text,
            cancel_button_text,  # pyright: ignore[reportArgumentType]
            minimum,
            maximum,
        )
        set_tabular_numbers(self.pb)
        self.root.addWidget(self.pb)
        self.setFixedSize(432, 112)
        self.setWindowFlags(self.pb.windowFlags() & ~Qt.WindowType.WindowCloseButtonHint)
        self.setWindowTitle(window_title)
        self.setWindowModality(Qt.WindowModality.ApplicationModal)

    def update_label(self, text: str):
        self.pb.setLabelText(text)

    def update_progress(self, value: int):
        self.pb.setValue(value)

    def _update_progress_unknown_iterable(self, value):
        if hasattr(value, "__getitem__"):
            self.update_progress(value[0])
        else:
            self.update_progress(value)

    def from_iterable_function(
        self, function: Callable, update_label_callback: Callable | None, *done_callbacks
    ):
        """Display the progress widget from a threaded iterable function.

        Method expects the iterable to yield the number of completed objects.
        """
        iterator = FunctionIterator(function)
        iterator.value.connect(lambda x: self._update_progress_unknown_iterable(x))
        if update_label_callback:
            iterator.value.connect(lambda x: self.update_label(update_label_callback(x)))

        self.show()

        runnable = CustomRunnable(lambda: iterator.run())
        runnable.done.connect(
            lambda: (self.hide(), self.deleteLater(), [callback() for callback in done_callbacks])
        )
        QThreadPool.globalInstance().start(runnable)
