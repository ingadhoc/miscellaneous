import { describe, expect, test } from "@odoo/hoot";
import { queryAllTexts, queryOne } from "@odoo/hoot-dom";
import { Component, xml } from "@odoo/owl";

import {
    Country,
    editValue,
    getCurrentOperator,
    getOperatorOptions,
    Partner,
    Player,
    Product,
    SELECTORS,
    selectOperator,
    selectValue,
    Stage,
    Team,
} from "@web/../tests/core/tree_editor/condition_tree_editor_test_helpers";
import {
    defineModels,
    getService,
    makeTestApp,
    mountWithCleanup,
} from "@web/../tests/web_test_helpers";
import { DomainSelector } from "@web/core/domain_selector/domain_selector";
import { ExpressionEditor } from "@web/core/expression_editor/expression_editor";
import { condition, connector } from "@web/core/tree_editor/condition_tree";
import { domainFromTree } from "@web/core/tree_editor/domain_from_tree";
import { render } from "@web/owl2/utils";
import {
    getRelativeCondition,
    makeRelativeCondition,
} from "@web_domain_relative_date/relative_date";

describe.current.tags("desktop");

defineModels([Partner, Product, Country, Stage, Team, Player]);

function getCurrentAmount() {
    const amount = queryOne(`${SELECTORS.valueEditor} input`).value;
    const select = queryOne(`${SELECTORS.valueEditor} select`);
    return `${amount} ${select.options[select.selectedIndex].label}`;
}

async function makeDomainSelector(params = {}) {
    const result = { domain: params.domain };

    class Parent extends Component {
        static components = { DomainSelector };
        static template = xml`<DomainSelector t-props="this.domainSelectorProps"/>`;
        setup() {
            this.domainSelectorProps = {
                resModel: "partner",
                readonly: false,
                isDebugMode: false,
                ...params,
                update: (domain) => {
                    result.domain = domain;
                    this.domainSelectorProps.domain = domain;
                    render(this);
                },
            };
        }
    }
    await mountWithCleanup(Parent);
    return result;
}

test("relative conditions round trip with the domains Odoo knows", async () => {
    const cases = [
        ["older", [10, "day"], { operator: "<", value: "today -10d" }],
        ["older", [0, "day"], { operator: "<", value: "today" }],
        ["later", [2, "week"], { operator: ">=", value: "today +2w +1d" }],
        ["recent", [3, "month"], { operator: "in range", value: ["date", "relativeRange", -3, "month"] }],
        ["upcoming", [1, "year"], { operator: "in range", value: ["date", "relativeRange", 1, "year"] }],
    ];
    for (const [kind, amount, expected] of cases) {
        expect(makeRelativeCondition(kind, amount, "date")).toEqual(expected);
        expect(getRelativeCondition(condition("date", expected.operator, expected.value))).toEqual({
            kind,
            amount,
        });
    }
    expect(getRelativeCondition(condition("date", "<", "2025-07-01"))).toBe(null);
    expect(getRelativeCondition(condition("date", "<=", "today -10d"))).toBe(null);
    expect(getRelativeCondition(condition("date", "<", "today -10d", true))).toBe(null);
});

test("date fields offer the relative conditions as operators", async () => {
    await makeDomainSelector({ domain: `[("date", "=", False)]` });
    expect(getOperatorOptions()).toInclude("more than ... ago");
    expect(getOperatorOptions()).toInclude("in the last ...");
    expect(getOperatorOptions()).toInclude("in the next ...");
    expect(getOperatorOptions()).toInclude("more than ... from now");
});

test("the relative conditions are not offered on other fields", async () => {
    await makeDomainSelector({ domain: `[("foo", "=", "abc")]` });
    expect(getOperatorOptions()).not.toInclude("more than ... ago");
});

test("choosing a relative condition writes a relative domain", async () => {
    const result = await makeDomainSelector({ domain: `[("datetime", "=", False)]` });

    await selectOperator("older");
    expect(result.domain).toBe(`[("datetime", "<", "today -10d")]`);
    expect(getCurrentOperator()).toBe("more than ... ago");
    expect(getCurrentAmount()).toBe("10 days");

    await editValue(5);
    expect(result.domain).toBe(`[("datetime", "<", "today -5d")]`);

    await selectValue("week");
    expect(result.domain).toBe(`[("datetime", "<", "today -5w")]`);

    await editValue(0);
    expect(result.domain).toBe(`[("datetime", "<", "today -0w")]`);
    expect(getCurrentAmount()).toBe("0 weeks");
    await editValue(5);

    await selectOperator("later");
    expect(result.domain).toBe(`[("datetime", ">=", "today +5w +1d")]`);

    // Further than about 1000 years the server can't build the date
    await selectValue("year");
    await editValue(5000);
    expect(result.domain).toBe(`[("datetime", ">=", "today +1000y +1d")]`);
    await editValue(-3);
    expect(result.domain).toBe(`[("datetime", ">=", "today +3y +1d")]`);
});

test("in the last and in the next use Odoo's relative range", async () => {
    const result = await makeDomainSelector({ domain: `[("date", "=", False)]` });

    await selectOperator("recent");
    expect(result.domain).toBe(`["&", ("date", ">=", "today -10d"), ("date", "<", "today")]`);
    expect(getCurrentOperator()).toBe("in the last ...");
    expect(getCurrentAmount()).toBe("10 days");
    expect(".o_relative_date_note").toHaveText("(excluding today)");

    await selectOperator("upcoming");
    expect(result.domain).toBe(`["&", ("date", ">", "today"), ("date", "<=", "today +10d")]`);
    expect(getCurrentOperator()).toBe("in the next ...");
    expect(".o_relative_date_note").toHaveText("(excluding today)");

    await editValue(0);
    expect(result.domain).toBe(`["&", ("date", ">", "today"), ("date", "<=", "today +1d")]`);
    expect(getCurrentOperator()).toBe("in the next ...");

    await selectOperator("later");
    expect(".o_relative_date_note").toHaveCount(0);
});

test("a native operator sharing the relative one leaves the relative condition", async () => {
    const result = await makeDomainSelector({ domain: `[("date", "=", False)]` });

    await selectOperator("upcoming");
    await selectOperator("in range");
    expect(getCurrentOperator()).toBe("is in");
    expect(result.domain).not.toInclude("today +10d");

    await selectOperator("older");
    await selectOperator("<");
    expect(getCurrentOperator()).toBe("before");
    expect(result.domain).not.toInclude("today");
});

test("an existing relative domain is read as a relative condition", async () => {
    await makeDomainSelector({ domain: `[("date", "<", "today -3w")]` });
    expect(getCurrentOperator()).toBe("more than ... ago");
    expect(getCurrentAmount()).toBe("3 weeks");
});

test("read mode shows the relative condition as a phrase", async () => {
    await makeDomainSelector({ domain: `[("datetime", "<", "today -10d")]`, readonly: true });
    const text = queryAllTexts(SELECTORS.condition).join(" ");
    expect(text).toInclude("more than 10 days ago");
    expect(text).not.toInclude("Invalid");
});

test("search descriptions show the relative condition as a phrase", async () => {
    await makeTestApp();
    const treeProcessor = getService("tree_processor");
    const older = condition("datetime", "<", "today -10d");
    expect(await treeProcessor.getDomainTreeDescription("partner", older)).toInclude(
        "more than 10 days ago"
    );
    expect(await treeProcessor.getDomainTreeTooltip("partner", older)).toInclude(
        "more than 10 days ago"
    );
    const recent = condition("date", "in range", ["date", "relativeRange", -1, "week"]);
    const description = await treeProcessor.getDomainTreeDescription("partner", recent);
    expect(description).toInclude("in the last 1 week (excluding today)");
    expect(description).not.toInclude("is in");
});

test("describing several conditions keeps the original domain", async () => {
    await makeTestApp();
    const treeProcessor = getService("tree_processor");
    const today = ["date", "today", false, false];
    const relatives = [
        condition("date", "<", "today -10d"),
        condition("date", ">=", "today +10d +1d"),
        condition("date", "in range", ["date", "relativeRange", -10, "day"]),
        condition("date", "in range", ["date", "relativeRange", 10, "day"]),
    ];
    for (const relative of relatives) {
        for (const value of ["|", "&"]) {
            const nested = connector("&", [relative, condition("foo", "=", "abc")]);
            const tree = connector(value, [
                relative,
                condition("date", "in range", today),
                connector(value === "|" ? "&" : "|", nested.children),
            ]);
            const domain = domainFromTree(tree);
            await treeProcessor.getDomainTreeDescription("partner", tree);
            await treeProcessor.getDomainTreeTooltip("partner", tree);
            const describe = await treeProcessor.makeGetConditionDescription("partner", tree);
            describe(tree.children[0]);
            expect(domainFromTree(tree)).toBe(domain);
        }
    }
});

test("a relative condition on a related record is described as a phrase", async () => {
    await makeTestApp();
    const treeProcessor = getService("tree_processor");
    const domain = `[("product_id", "any", ["&", ("name", "ilike", "a"), ("create_date", "<", "today -10d")])]`;
    const tree = await treeProcessor.treeFromDomain("partner", domain);
    const description = await treeProcessor.getDomainTreeDescription("partner", tree);
    expect(description).toInclude("more than 10 days ago");
    expect(description).not.toInclude("Invalid");
    expect(domainFromTree(tree)).toInclude("today -10d");
});

test("the expression editor does not offer the relative conditions", async () => {
    await mountWithCleanup(ExpressionEditor, {
        props: {
            resModel: "partner",
            fields: { date: { name: "date", string: "Date", type: "date", searchable: true } },
            expression: "date == False",
            update: () => {},
        },
    });
    expect(getOperatorOptions()).toInclude("is set");
    expect(getOperatorOptions()).not.toInclude("more than ... ago");
});
