/** @odoo-module **/

import { registry } from "@web/core/registry";
import { RPCError } from "@web/core/network/rpc";
import { UncaughtPromiseError } from "@web/core/errors/error_service";
import { SessionExpiredDialog } from "@web/core/errors/error_dialogs";
import { useService } from "@web/core/utils/hooks";

/**
 * A download (report, export) is a plain http request, not a JSON-RPC one, so
 * an expired session comes back as werkzeug's HTML "400 Bad Request" page and
 * download.js turns it into a generic RPCError with the page text in debug.
 */
export function isDownloadCsrfError(error) {
    return (
        error instanceof RPCError &&
        !error.exceptionName &&
        typeof error.data?.debug === "string" &&
        error.data.debug.startsWith("400") &&
        error.data.debug.includes("invalid CSRF token")
    );
}

export function sessionExpiredDownloadHandler(env, error, originalError) {
    if (!(error instanceof UncaughtPromiseError) || !isDownloadCsrfError(originalError)) {
        return false;
    }
    error.unhandledRejectionEvent.preventDefault();
    useService("dialog").add(SessionExpiredDialog, {
        message: originalError.message,
        name: originalError.name,
        data: originalError.data,
    });
    return true;
}

// Must run before web's rpcErrorHandler (sequence 97).
registry
    .category("error_handlers")
    .add("sessionExpiredDownloadHandler", sessionExpiredDownloadHandler, { sequence: 96 });
