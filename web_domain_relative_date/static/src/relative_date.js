import { Component, useProps } from "@odoo/owl";
import { DomainSelector } from "@web/core/domain_selector/domain_selector";
import { _t } from "@web/core/l10n/translation";
import { condition, Expression, operate } from "@web/core/tree_editor/condition_tree";
import { TreeEditor } from "@web/core/tree_editor/tree_editor";
import { treeProcessorService } from "@web/core/tree_editor/tree_processor";
import { getValueEditorInfo } from "@web/core/tree_editor/tree_editor_value_editors";
import { patch } from "@web/core/utils/patch";

const DATE_TYPES = ["date", "datetime"];
const SMART_UNITS = { day: "d", week: "w", month: "m", year: "y" };
const UNITS = Object.fromEntries(Object.entries(SMART_UNITS).map(([unit, smart]) => [smart, unit]));
const DEFAULT_AMOUNT = [10, "day"];
// About 1000 years: further away, the server can't build the date
const MAX_AMOUNT = { day: 365000, week: 52000, month: 12000, year: 1000 };

/**
 * The four relative conditions, stored as domains Odoo already knows:
 * "older" and "later" as one comparison, "recent" and "upcoming" as Odoo's relative range.
 */
export const RELATIVE_CONDITIONS = {
    older: {
        label: () => _t("more than ... ago"),
        phrase: (amount) => _t("more than %(amount)s ago", { amount }),
    },
    recent: {
        label: () => _t("in the last ..."),
        phrase: (amount) => _t("in the last %(amount)s (excluding today)", { amount }),
        note: () => _t("(excluding today)"),
    },
    upcoming: {
        label: () => _t("in the next ..."),
        phrase: (amount) => _t("in the next %(amount)s (excluding today)", { amount }),
        note: () => _t("(excluding today)"),
    },
    later: {
        label: () => _t("more than ... from now"),
        phrase: (amount) => _t("more than %(amount)s from now", { amount }),
    },
};

function isDateField(fieldDef) {
    return DATE_TYPES.includes(fieldDef?.type);
}

function smartDate(sign, [amount, unit]) {
    // An empty amount keeps its unit, so it is not lost while typing another one
    return amount || unit !== "day" ? `today ${sign}${amount}${SMART_UNITS[unit]}` : "today";
}

/**
 * Read a condition as one of the relative conditions.
 * @returns {{kind: string, amount: [number, string]} | null}
 */
export function getRelativeCondition(node) {
    const { operator, value } = node;
    if (node.negate) {
        return null;
    }
    if (operator === "<" && typeof value === "string") {
        const match = value.match(/^today(?: -(\d+)([dwmy]))?$/);
        if (match) {
            return { kind: "older", amount: [Number(match[1] || 0), UNITS[match[2] || "d"]] };
        }
    }
    if (operator === ">=" && typeof value === "string") {
        const match = value.match(/^today(?: \+(\d+)([dwmy]))? \+1d$/);
        if (match) {
            return { kind: "later", amount: [Number(match[1] || 0), UNITS[match[2] || "d"]] };
        }
    }
    if (operator === "in range" && Array.isArray(value) && value[1] === "relativeRange") {
        const diff = Number(value[2]);
        if (diff) {
            return { kind: diff < 0 ? "recent" : "upcoming", amount: [Math.abs(diff), value[3]] };
        }
    }
    return null;
}

/**
 * Build the operator and value of a relative condition.
 * @returns {{operator: string, value: any}}
 */
export function makeRelativeCondition(kind, [amount, unit], fieldType) {
    // Odoo reads an empty relative range as "today", which is another condition
    const min = ["recent", "upcoming"].includes(kind) ? 1 : 0;
    amount = Math.min(Math.max(min, Math.trunc(Number(amount) || 0)), MAX_AMOUNT[unit]);
    switch (kind) {
        case "older":
            return { operator: "<", value: smartDate("-", [amount, unit]) };
        case "later":
            return { operator: ">=", value: `${smartDate("+", [amount, unit])} +1d` };
        case "recent":
            return { operator: "in range", value: [fieldType, "relativeRange", -amount, unit] };
        case "upcoming":
            return { operator: "in range", value: [fieldType, "relativeRange", amount, unit] };
    }
}

export function describeAmount([amount, unit]) {
    const plural = amount !== 1;
    const label = {
        day: plural ? _t("days") : _t("day"),
        week: plural ? _t("weeks") : _t("week"),
        month: plural ? _t("months") : _t("month"),
        year: plural ? _t("years") : _t("year"),
    }[unit];
    return `${amount} ${label}`;
}

function unitOptions() {
    return [
        ["day", _t("days")],
        ["week", _t("weeks")],
        ["month", _t("months")],
        ["year", _t("years")],
    ];
}

export class RelativeAmount extends Component {
    static template = "web_domain_relative_date.RelativeAmount";
    props = useProps(["value", "update", "relativeInfo", "note"]);

    get rangeInfo() {
        const info = this.props.relativeInfo;
        return {
            ...info,
            extractProps: (params) => {
                const props = info.extractProps(params);
                const relativeSelect = props.relativeSelect;
                return {
                    ...props,
                    relativeSelect: {
                        ...relativeSelect,
                        extractProps: (selectParams) => ({
                            ...relativeSelect.extractProps(selectParams),
                            options: unitOptions(),
                        }),
                    },
                };
            },
        };
    }

    update([amount, unit]) {
        return this.props.update([Math.abs(Math.trunc(Number(amount) || 0)), unit]);
    }
}

// Only for domains: expressions (e.g. Studio's modifiers) can't resolve smart dates
export class RelativeDateTreeEditor extends TreeEditor {
    static components = { ...TreeEditor.components, TreeEditor: RelativeDateTreeEditor };

    getOperatorEditorInfo(node) {
        const info = super.getOperatorEditorInfo(node);
        if (!isDateField(this.getFieldDef(node.path))) {
            return info;
        }
        const relative = getRelativeCondition(node);
        const options = Object.entries(RELATIVE_CONDITIONS).map(([kind, { label }]) => [
            kind,
            label(),
        ]);
        return {
            ...info,
            extractProps: (params) => {
                const props = info.extractProps(params);
                return {
                    ...props,
                    value: relative ? relative.kind : props.value,
                    options: [...options, ...props.options],
                };
            },
            stringify: (value) =>
                relative ? RELATIVE_CONDITIONS[relative.kind].label() : info.stringify(value),
        };
    }

    getValueEditorInfo(node) {
        const fieldDef = this.getFieldDef(node.path);
        const relative = isDateField(fieldDef) && getRelativeCondition(node);
        if (!relative) {
            return super.getValueEditorInfo(node);
        }
        const relativeInfo = getValueEditorInfo(fieldDef, "relative");
        return {
            component: RelativeAmount,
            extractProps: ({ update }) => ({
                value: relative.amount,
                update: (amount) =>
                    update(makeRelativeCondition(relative.kind, amount, fieldDef.type).value),
                relativeInfo,
                note: RELATIVE_CONDITIONS[relative.kind].note?.() || "",
            }),
            isSupported: () => true,
            defaultValue: () => node.value,
            stringify: () => describeAmount(relative.amount),
        };
    }

    _updateLeafOperator(node, operator, negate) {
        if (!(operator in RELATIVE_CONDITIONS)) {
            if (getRelativeCondition(node)) {
                // Odoo keeps a value its operator supports, which would read as relative again
                node.value = null;
            }
            return super._updateLeafOperator(node, operator, negate);
        }
        const fieldDef = this.getFieldDef(node.path);
        const amount = getRelativeCondition(node)?.amount || DEFAULT_AMOUNT;
        Object.assign(node, makeRelativeCondition(operator, amount, fieldDef.type), { negate: false });
    }
}

patch(DomainSelector, {
    components: { ...DomainSelector.components, TreeEditor: RelativeDateTreeEditor },
});

// Descriptions print Expression operators and values as they are, and a Name node survives cloning
function label(text) {
    return new Expression({ type: 5, value: String(text) });
}

function labelCondition(node) {
    const relative = getRelativeCondition(node);
    if (relative) {
        const phrase = RELATIVE_CONDITIONS[relative.kind].phrase(describeAmount(relative.amount));
        return condition(node.path, label(phrase), label(""), false, node.isProperty);
    }
}

// On a copy: the original tree is still used to build the domain
function labelTree(tree) {
    return operate(labelCondition, tree);
}

patch(treeProcessorService, {
    start() {
        const service = super.start(...arguments);
        return {
            ...service,
            getDomainTreeDescription: (resModel, tree, ...args) =>
                service.getDomainTreeDescription(resModel, labelTree(tree), ...args),
            getDomainTreeTooltip: (resModel, tree) =>
                service.getDomainTreeTooltip(resModel, labelTree(tree)),
            async makeGetConditionDescription(...args) {
                const getDescription = await service.makeGetConditionDescription(...args);
                return (node) => getDescription(labelCondition(node) || node);
            },
        };
    },
});
