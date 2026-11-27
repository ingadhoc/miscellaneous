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
 *                                 (el padre recarga el record y refresca cdState).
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
        // Guardar el registro antes de abrir el diálogo (igual que las traducciones).
        const saved = await this.props.record.save();
        if (!saved) {
            return;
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
            onSaved: async () => {
                await this.props.record.load();
                if (this.props.onSaved) {
                    await this.props.onSaved();
                }
            },
        });
    }
}
