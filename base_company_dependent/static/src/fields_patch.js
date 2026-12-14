/** @odoo-module **/
/**
 * Patches all company_dependent-aware field types with the building-icon button
 * and fallback CSS class.
 *
 * When a field has `company_dependent: true` in the model definition:
 *   1. Injects a CompanyDependentButton (business icon) next to the input.
 *   2. Applies the CSS class `o_cd_fallback` when the value comes from the
 *      global fallback (no specific key set for the current company in the JSON).
 *
 * A single `makeCDPatch()` factory produces the identical mixin for every
 * field type, keeping the logic in one place.
 */

import { onWillStart, proxy, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { user } from "@web/core/user";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { BooleanField } from "@web/views/fields/boolean/boolean_field";
import { CharField } from "@web/views/fields/char/char_field";
import { DateTimeField } from "@web/views/fields/datetime/datetime_field";
import { Field } from "@web/views/fields/field";
import { FloatField } from "@web/views/fields/float/float_field";
import { IntegerField } from "@web/views/fields/integer/integer_field";
import { Many2OneField } from "@web/views/fields/many2one/many2one_field";
import { MonetaryField } from "@web/views/fields/monetary/monetary_field";
import { SelectionField } from "@web/views/fields/selection/selection_field";
import { TextField } from "@web/views/fields/text/text_field";
import { CompanyDependentButton } from "./company_dependent_button";

// ─────────────────────────────────────────────────────────────────────────────
// Shared mixin factory
// ─────────────────────────────────────────────────────────────────────────────

/**
 * Returns the patch object to apply to a field prototype.
 * Hooks (useService / proxy) are always called unconditionally to comply
 * with OWL's hook ordering rules.
 *
 * Exported so bridge modules can patch field types that live outside `web`
 * (e.g. `html_company_dependent` for the editor's HtmlField).
 */

export function makeCDPatch() {
    return {
        setup() {
            super.setup();
            this._cdService = useService("company_dependent");
            this._cdState = proxy({ isSpecific: null });
            // Not declared by the field's own props, so read it from the raw props.
            this._cdModeOption = useProps.static("companyDependentMode");
            if (this.isCompanyDependent) {
                onWillStart(() => this._loadCDMeta());
            }
        },

        /**
         * True when the field is marked as company_dependent in the model,
         * OR when explicitly opted-in via field options.
         *
         * With a single company there is nothing to manage per company: the
         * core hides its own indicator the same way (`form_label.js`), and
         * showing the button would also fire the metadata RPC for nothing.
         */
        get isCompanyDependent() {
            if (user.allowedCompanies.length <= 1) return false;
            const fieldDef = this.props.record?.fields?.[this.props.name];
            if (fieldDef?.company_dependent === true) return true;
            // Explicit opt-in via options="{'company_dependent_mode': 'orm'}"
            return this._cdModeOption === "orm";
        },

        /**
         * Returns the persistence mode for the company_dependent dialog.
         * 'orm' for computed/related fields, 'json' for native JSONB fields.
         */
        get cdMode() {
            if (this._cdModeOption === "orm") return "orm";
            return null; // let backend auto-detect
        },

        /**
         * Fetches the isSpecific flag from the company_dependent service.
         * The service joins the questions of the same tick — every field of
         * every row of a list — into a single call, and caches the answer.
         */
        async _loadCDMeta() {
            const { resModel, resId } = this.props.record;
            if (!resId) return;
            const meta = await this._cdService.getMetaForRecord(resModel, resId, [this.props.name]);
            this._cdState.isSpecific = meta[this.props.name] ?? false;
        },
    };
}

// ─────────────────────────────────────────────────────────────────────────────
// Apply patches, register sub-component, and assign extended templates.
// ─────────────────────────────────────────────────────────────────────────────

const FIELDS = [
    Many2OneField,
    SelectionField,
    CharField,
    IntegerField,
    FloatField,
    MonetaryField,
    BooleanField,
    DateTimeField,
    TextField,
];

for (const FieldComponent of FIELDS) {
    patch(FieldComponent.prototype, makeCDPatch());
    FieldComponent.components = { ...FieldComponent.components, CompanyDependentButton };
}

/**
 * Subclasses loaded before this file (e.g. ``Many2OneBankField``) copied their
 * parent's ``components`` without the button but still inherit the patched
 * template, so a company_dependent field using them would fail to render.
 */
export function addButtonToFieldSubclasses() {
    for (const { component } of registry.category("fields").getAll()) {
        if (
            FIELDS.some((Field) => component?.prototype instanceof Field) &&
            !component.components?.CompanyDependentButton
        ) {
            component.components = { ...component.components, CompanyDependentButton };
        }
    }
}

addButtonToFieldSubclasses();

// Field components only receive what their extractProps returns, so the
// view option has to be forwarded explicitly.
patch(Field.prototype, {
    get fieldComponentProps() {
        const props = super.fieldComponentProps;
        const mode = this.props.fieldInfo?.options?.company_dependent_mode;
        const component = this.field.component;
        if (mode && FIELDS.some((F) => component === F || component?.prototype instanceof F)) {
            props.companyDependentMode = mode;
        }
        return props;
    },
});

// Each class points to its own extended template defined in templates.xml.
Many2OneField.template = "base_company_dependent.Many2OneField";
SelectionField.template = "base_company_dependent.SelectionField";
CharField.template = "base_company_dependent.CharField";
IntegerField.template = "base_company_dependent.IntegerField";
FloatField.template = "base_company_dependent.FloatField";
MonetaryField.template = "base_company_dependent.MonetaryField";
BooleanField.template = "base_company_dependent.BooleanField";
DateTimeField.template = "base_company_dependent.DateTimeField";
TextField.template = "base_company_dependent.TextField";
