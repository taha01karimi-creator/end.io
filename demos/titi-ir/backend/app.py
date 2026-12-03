"""Cheshmak store: JSON API plus the static site, served from one process."""

from flask import Flask, jsonify, request, send_from_directory

import config
import database
from api import catalog, orders


def create_app():
    database.init_db()

    app = Flask(__name__, static_folder=None)
    app.json.ensure_ascii = False
    app.config["MAX_CONTENT_LENGTH"] = 256 * 1024

    app.register_blueprint(catalog.bp)
    app.register_blueprint(orders.bp)

    @app.get("/")
    def index():
        return send_from_directory(config.SITE_DIR, "index.html")

    @app.get("/<path:filename>")
    def static_file(filename):
        target = config.SITE_DIR / filename
        if not target.is_file():
            return jsonify({"ok": False, "error": "فایل پیدا نشد."}), 404
        return send_from_directory(config.SITE_DIR, filename)

    @app.errorhandler(404)
    def not_found(_error):
        if request.path.startswith("/api/"):
            return jsonify({"ok": False, "error": "مسیر پیدا نشد."}), 404
        return send_from_directory(config.SITE_DIR, "index.html"), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify({"ok": False, "error": "این متد مجاز نیست."}), 405

    @app.errorhandler(500)
    def server_error(_error):
        return jsonify({"ok": False, "error": "خطای داخلی سرور."}), 500

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host=config.HOST, port=config.PORT, debug=config.DEBUG)
