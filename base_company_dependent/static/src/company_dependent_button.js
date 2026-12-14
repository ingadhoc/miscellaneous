/** @odoo-module **/

import { Component, types, usePlugin, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { NotificationPlugin } from "@web/core/notifications/notification_plugin";
import { useOwnedDialogs } from "@web/core/utils/hooks";
import { CompanyDependentDialog } from "./company_dependent_dialog";

/**
 * Botón de ícono business que se muestra junto a campos Many2one
 * que tienen company_dependent === true.
 *
 * El estado ``isSpecific`` lo gestiona el Many2OneField padre a través del
 * servicio ``company_dependent``, y lo pasa como prop.
 *
 * Props:
 *   - fieldName  {string}       : nombre técnico del campo.
 *   - record     {Record}       : instancia del record del formulario.
 *   - isSpecific {boolean|null|undefined} : null = cargando, true = específico,
 *                                 false = fallback, undefined = no aplica (ajustes).
 *   - onSaved    {Function}     : callback llamado tras guardar en el diálogo
 *                                 (el padre refresca cdState).
 */
export class CompanyDependentButton extends Component {
    static template = "base_company_dependent.CompanyDependentButton";
    props = useProps({
        fieldName: types.string().optional(),
        fieldString: types.string(),
        required: types.boolean(),
        record: types.object(),
        // Left undefined where no specific/default state applies (settings).
        isSpecific: types.or([types.literal(null), types.boolean()]).optional(),
        onSaved: types.function().optional(),
        mode: types.or([types.literal(null), types.string()]).optional(),
        // Settings only: the fields of the <setting> block that vary per
        // company, already resolved, in view order.
        fields: types.array(types.object()).optional(),
    });

    setup() {
        this.addDialog = useOwnedDialogs();
        this.notification = usePlugin(NotificationPlugin);
    }

    /**
     * Ajustes: el registro es transitorio y solo se aplica con el «Guardar»
     * de la pantalla, que además de escribir los campos corre parámetros,
     * grupos y módulos.
     */
    get isSettingsRecord() {
        return this.props.record.resModel === "res.config.settings";
    }

    get title() {
        if (this.props.isSpecific === undefined) {
            return _t("Values set here are company-specific. Click to manage.");
        }
        if (this.props.isSpecific === null) {
            return _t("Loading company information…");
        }
        return this.props.isSpecific
            ? _t("Specific value for this company. Click to manage.")
            : _t("Default value (fallback). Click to manage.");
    }

    _notifyNotManageable() {
        this.notification.add(
            _t("These values are company-specific. Switch company to see or edit values for other companies."),
            { type: "info" },
        );
    }

    /**
     * Refreshes the settings page with what the dialog just wrote for the
     * current company.
     *
     * Reloading the record instead would re-run ``onchange`` on a transient
     * record that was never saved, dropping the page's pending edits; and
     * leaving the stale value in place would write it back over the dialog's
     * on the next page save.
     */
    async _refreshSettingsValues(companyValues) {
        const record = this.props.record;
        const changes = {};
        for (const [fieldName, value] of Object.entries(companyValues || {})) {
            if (fieldName in record.activeFields) {
                changes[fieldName] = value;
            }
        }
        if (Object.keys(changes).length) {
            await record.update(changes);
        }
    }

    async onClick() {
        const fields = this.props.fields;
        if (!this.props.fieldName && !(fields && fields.length)) {
            this._notifyNotManageable();
            return;
        }
        // Cerrar cualquier AutoComplete/dropdown abierto en el formulario antes
        // de guardar, para evitar que el dropdown del campo aparezca detrás del diálogo.
        if (document.activeElement && document.activeElement !== document.body) {
            document.activeElement.blur();
        }
        if (this.isSettingsRecord) {
            // Guardar acá aplicaría los ajustes a medias: `save()` escribe en
            // res.company los related `company_id.*` y deja sin aplicar el
            // resto (parámetros del sistema, grupos, módulos), que solo corre
            // el «Guardar» de la pantalla. Si después se descarta, lo de la
            // compañía ya quedó escrito. El diálogo lee y escribe res.company
            // por su cuenta, así que no necesita el registro guardado.
            if (await this.props.record.isDirty()) {
                this.notification.add(
                    _t(
                        "This page has unsaved changes, which this dialog does not apply. " +
                            "Save the page to apply them.",
                    ),
                    { type: "warning" },
                );
            }
        } else {
            // Guardar el registro antes de abrir el diálogo (igual que las traducciones).
            const saved = await this.props.record.save();
            if (!saved) {
                return;
            }
        }
        const { resModel, resId } = this.props.record;
        this.addDialog(CompanyDependentDialog, {
            fieldName: this.props.fieldName,
            fieldString: this.props.fieldString,
            fields,
            required: this.props.required,
            resId,
            resModel,
            mode: this.props.mode || null,
            onSaved: async (companyValues) => {
                if (this.isSettingsRecord) {
                    await this._refreshSettingsValues(companyValues);
                } else {
                    await this.props.record.load();
                }
                if (this.props.onSaved) {
                    await this.props.onSaved();
                }
            },
        });
    }
}
