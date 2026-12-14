/** @odoo-module **/
/**
 * Replaces the html cell of the per-company dialog with the Odoo editor.
 *
 * Without this module the dialog edits the html source in a textarea, which is
 * all `base_company_dependent` can offer: the editor lives in `html_editor`.
 *
 * The editor keeps its own content while it is open, so what the user typed is
 * read back from it — on blur and again before saving — instead of on every
 * keystroke: writing to the dialog state re-renders the whole table.
 */

import { CompanyDependentDialog } from "@base_company_dependent/company_dependent_dialog";
import { MAIN_PLUGINS } from "@html_editor/plugin_sets";
import { Wysiwyg } from "@html_editor/wysiwyg";
import { markup } from "@odoo/owl";
import { localization } from "@web/core/l10n/localization";
import { patch } from "@web/core/utils/patch";

CompanyDependentDialog.components = { ...CompanyDependentDialog.components, Wysiwyg };

patch(CompanyDependentDialog.prototype, {
    setup() {
        super.setup();
        // Plain objects, not state: they must not trigger a re-render while
        // the user is typing inside an editor.
        this._htmlEditors = {};
        this._htmlDirty = new Set();
        this.state.htmlKeys = {};
        this.state.htmlReload = 0;
    },

    _htmlKey(field, row) {
        return `${field.field_name}-${row.company_id}`;
    },

    /** Changing it destroys and re-creates the editor with fresh content.
     * It carries the reload counter besides the counter of the cell: a reload
     * that only zeroed the second one left untouched every cell still at 0,
     * and a save the server skipped kept showing what was typed. */
    htmlCellKey(field, row) {
        const key = this._htmlKey(field, row);
        return `cd-html-${key}-${this.state.htmlReload}-${this.state.htmlKeys[key] || 0}`;
    },

    _bumpHtmlKey(field, row) {
        const key = this._htmlKey(field, row);
        this.state.htmlKeys = { ...this.state.htmlKeys, [key]: (this.state.htmlKeys[key] || 0) + 1 };
        delete this._htmlEditors[key];
        this._htmlDirty.delete(key);
    },

    getHtmlConfig(field, row) {
        const key = this._htmlKey(field, row);
        return {
            // Markup, not a plain string: the editor renders a string as
            // text and the markup would come back escaped.
            content: markup(this.getDisplayValue(field, row) || ""),
            Plugins: MAIN_PLUGINS,
            baseContainers: ["DIV", "P"],
            direction: localization.direction || "ltr",
            // Plugins of the editor read it when they load media, a link or
            // the AI prompt; without it the editor throws on destroy.
            getRecordInfo: () => ({
                resModel: this.props.resModel,
                resId: this.props.resId,
                field: field.field_name,
            }),
            onChange: () => this._htmlDirty.add(key),
        };
    },

    onHtmlEditorLoad(field, row, editor) {
        this._htmlEditors[this._htmlKey(field, row)] = editor;
    },

    /** Moves what the editor holds into the pending changes of the dialog. */
    flushHtmlCell(field, row) {
        const key = this._htmlKey(field, row);
        if (!this._htmlDirty.has(key)) return;
        const editor = this._htmlEditors[key];
        if (!editor) return;
        const value = editor.getContent();
        this._htmlDirty.delete(key);
        this._setChange(field, row, { value_id: value, display_value: value, is_reset: false });
    },

    _flushHtmlCells() {
        for (const field of this.state.fields) {
            if (field.field_type !== "html") continue;
            for (const row of this.state.rows) {
                this.flushHtmlCell(field, row);
            }
        }
    },

    /** Saving from the keyboard skips the blur, so the flush runs here too. */
    async _saveChanges() {
        this._flushHtmlCells();
        return super._saveChanges();
    },

    // Reset and copy write the cell from outside its editor: it has to be
    // rebuilt to show the new value.
    onResetRow(field, row) {
        super.onResetRow(field, row);
        if (field.field_type === "html") {
            this._bumpHtmlKey(field, row);
        }
    },

    onCopyToChildren(row) {
        this._flushHtmlCells();
        super.onCopyToChildren(row);
        for (const field of this.state.fields) {
            if (field.field_type !== "html") continue;
            for (const other of this.state.rows) {
                if (other.company_id !== row.company_id) {
                    this._bumpHtmlKey(field, other);
                }
            }
        }
    },

    async _loadValues() {
        await super._loadValues();
        this._htmlEditors = {};
        this._htmlDirty.clear();
        this.state.htmlKeys = {};
        this.state.htmlReload++;
    },
});
