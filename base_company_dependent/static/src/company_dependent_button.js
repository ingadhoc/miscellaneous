/** @odoo-module **/

import { Component, types, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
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
 *   - isSpecific {boolean|null} : null = cargando, true = específico, false = fallback.
 *   - onSaved    {Function}     : callback llamado tras guardar en el diálogo
 *                                 (el padre recarga el record y refresca cdState).
 */
export class CompanyDependentButton extends Component {
    static template = "base_company_dependent.CompanyDependentButton";
<<<<<<< 5285d46b6952aa2d9680515ee2a76702a00d0c36
    props = useProps({
        fieldName: types.string(),
        fieldString: types.string(),
        required: types.boolean(),
        record: types.object(),
        isSpecific: types.or([types.literal(null), types.boolean()]),
        onSaved: types.function().optional(),
    });
||||||| e1d2464c323c77fb25dcea81f414992324f1d468
    static props = {
        fieldName: { type: String, optional: true },
        fieldString: { type: String },
        required: { type: Boolean },
        record: { type: Object },
        // Left undefined where no specific/default state applies (settings).
        isSpecific: { validate: (v) => v === null || typeof v === "boolean", optional: true },
        onSaved: { type: Function, optional: true },
        mode: { validate: (v) => v == null || typeof v === "string", optional: true },
    };
=======
    static props = {
        fieldName: { type: String, optional: true },
        fieldString: { type: String },
        required: { type: Boolean },
        record: { type: Object },
        // Left undefined where no specific/default state applies (settings).
        isSpecific: { validate: (v) => v === null || typeof v === "boolean", optional: true },
        onSaved: { type: Function, optional: true },
        mode: { validate: (v) => v == null || typeof v === "string", optional: true },
        // Settings only: the fields of the <setting> block that vary per
        // company, already resolved, in view order.
        fields: { type: Array, element: Object, optional: true },
    };
>>>>>>> 1965a204c0bf71395ac3c429a1029bfa3ac80e47

    setup() {
        this.addDialog = useOwnedDialogs();
    }

    get title() {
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
<<<<<<< 5285d46b6952aa2d9680515ee2a76702a00d0c36
||||||| e1d2464c323c77fb25dcea81f414992324f1d468
        if (!this.props.fieldName) {
            this.notification.add(
                _t("These values are company-specific. Switch company to see or edit values for other companies."),
                { type: "info" },
            );
            return;
        }
=======
        const fields = this.props.fields;
        if (!this.props.fieldName && !(fields && fields.length)) {
            this._notifyNotManageable();
            return;
        }
>>>>>>> 1965a204c0bf71395ac3c429a1029bfa3ac80e47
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
            onSaved: async () => {
                await this.props.record.load();
                if (this.props.onSaved) {
                    await this.props.onSaved();
                }
            },
        });
    }
}
