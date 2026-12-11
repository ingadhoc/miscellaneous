/** @odoo-module **/
/**
 * Adds the building-icon button to html fields that depend on the company.
 *
 * `HtmlField` lives in `html_editor`, so it cannot be patched from
 * `base_company_dependent` without pulling the editor into a module that only
 * needs `base` and `web`. This bridge carries that dependency and reuses the
 * same mixin as every other field type.
 */

import { CompanyDependentButton } from "@base_company_dependent/company_dependent_button";
import { makeCDPatch } from "@base_company_dependent/fields_patch";
import { HtmlField } from "@html_editor/fields/html_field";
import { patch } from "@web/core/utils/patch";

patch(HtmlField.prototype, makeCDPatch());
HtmlField.components = { ...HtmlField.components, CompanyDependentButton };
HtmlField.props = {
    ...HtmlField.props,
    companyDependentMode: { type: String, optional: true },
};
HtmlField.template = "html_company_dependent.HtmlField";
