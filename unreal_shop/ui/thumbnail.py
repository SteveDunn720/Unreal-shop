"""Asynchronous local Unreal Remote Control thumbnail client."""

import json

from PySide6 import QtCore, QtGui, QtNetwork


class ThumbnailClient(QtCore.QObject):
    ready = QtCore.Signal(str, QtGui.QIcon)
    failed = QtCore.Signal(str, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.network = QtNetwork.QNetworkAccessManager(self)
        self.network.setProxy(
            QtNetwork.QNetworkProxy(QtNetwork.QNetworkProxy.ProxyType.NoProxy)
        )
        self.cache = {}
        self.pending = set()
        self.generation = 0

    def clear(self):
        self.generation += 1
        self.cache.clear()
        self.pending.clear()

    def request(self, path):
        if path in self.cache:
            return self.cache[path]
        if path in self.pending:
            return None
        object_path = (
            path
            if "." in path.rsplit("/", 1)[-1]
            else f"{path}.{path.rsplit('/', 1)[-1]}"
        )
        request = QtNetwork.QNetworkRequest(
            QtCore.QUrl("http://127.0.0.1:30010/remote/object/thumbnail")
        )
        request.setHeader(
            QtNetwork.QNetworkRequest.KnownHeaders.ContentTypeHeader, "application/json"
        )
        request.setTransferTimeout(5000)
        request.setAttribute(
            QtNetwork.QNetworkRequest.Attribute.RedirectPolicyAttribute,
            QtNetwork.QNetworkRequest.RedirectPolicy.ManualRedirectPolicy,
        )
        body = QtCore.QByteArray(json.dumps({"objectPath": object_path}).encode())
        self.pending.add(path)
        generation = self.generation
        reply = self.network.put(request, body)
        reply.finished.connect(lambda: self._finish(path, reply, generation))
        return None

    def _finish(self, path, reply, generation):
        try:
            if generation != self.generation:
                return
            self.pending.discard(path)
            if reply.error() != QtNetwork.QNetworkReply.NetworkError.NoError:
                self.failed.emit(path, reply.errorString())
                return
            pixmap = QtGui.QPixmap()
            if not pixmap.loadFromData(reply.readAll()):
                self.failed.emit(path, "Thumbnail response was not a supported image.")
                return
            icon = QtGui.QIcon(pixmap)
            self.cache[path] = icon
            self.ready.emit(path, icon)
        finally:
            reply.deleteLater()
