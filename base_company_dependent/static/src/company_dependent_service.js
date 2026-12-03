/** @odoo-module **/

import { registry } from "@web/core/registry";

/**
 * Servicio centralizado para el fetching y caché del metadata
 * de campos company_dependent.
 *
 * - Las preguntas del mismo tick —cada campo de cada fila de una lista— se
 *   juntan en UNA llamada RPC con la unión de los registros y de los campos.
 * - Se piden solo los campos que la vista dibuja: resolver todos los del
 *   modelo cuesta un contexto de compañía por campo y por registro.
 * - El resultado se cachea hasta que se llame a ``invalidate()``.
 */
class CompanyDependentService {
    constructor(env, { orm }) {
        this.orm = orm;
        /**
         * Mapa de cacheKey → {fields: Set<string>, meta: Object} ya resuelto.
         * `fields` dice por cuáles se preguntó: un campo ausente de `meta`
         * que está en `fields` es un False, no un "falta pedirlo".
         * @type {Map<string, {fields: Set<string>, meta: Object}>}
         */
        this._cache = new Map();
        /**
         * Tandas en vuelo de metadata, por modelo.
         * @type {Map<string, {ids: Set<number>, fields: Set<string>, promise: Promise}>}
         */
        this._metaBatches = new Map();
        /**
         * Tandas en vuelo de resolveManageableFields, por cacheKey.
         * @type {Map<string, {names: Set<string>, promise: Promise}>}
         */
        this._batches = new Map();
    }

    _key(resModel, resId) {
        return `${resModel}:${resId}`;
    }

    /**
     * Devuelve qué campos de ``candidates`` puede gestionar el diálogo.
     *
     * Una pantalla de Ajustes tiene decenas de bloques y cada uno pregunta por
     * los suyos: las preguntas del mismo tick se juntan en UNA llamada con la
     * unión de los nombres, y cada bloque filtra después los propios. Así la
     * pantalla paga una consulta, no una por bloque.
     *
     * @returns {Promise<Array<{field_name: string, field_string: string}>>}
     *          los gestionables de toda la tanda, no solo los de quien pregunta.
     */
    resolveManageableFields(resModel, resId, candidates) {
        const key = this._key(resModel, resId);
        if (!this._batches.has(key)) {
            const batch = { names: new Set(), promise: null };
            // El microtask corre cuando terminaron de montarse los bloques de
            // esta tanda, así que para entonces `names` ya los tiene a todos.
            batch.promise = Promise.resolve().then(() => {
                this._batches.delete(key);
                return this.orm.call("base.company.dependent", "resolve_manageable_fields", [
                    resModel,
                    resId,
                    [...batch.names],
                ]);
            });
            this._batches.set(key, batch);
        }
        const batch = this._batches.get(key);
        for (const name of candidates || []) {
            batch.names.add(name);
        }
        return batch.promise;
    }

    /**
     * Invalida la caché para un registro (llamar después de guardar desde el dialog).
     */
    invalidate(resModel, resId) {
        this._cache.delete(this._key(resModel, resId));
    }

    /**
     * Devuelve ``{fieldName: is_specific}`` para los campos pedidos de un
     * registro, de caché si ya se preguntó por todos ellos.
     *
     * @param {string} resModel
     * @param {number} resId
     * @param {string[]} fieldNames campos que la vista dibuja.
     * @returns {Promise<Object>}
     */
    async getMetaForRecord(resModel, resId, fieldNames) {
        if (!resId) return {};
        const names = fieldNames || [];
        const cached = this._cache.get(this._key(resModel, resId));
        if (cached && names.every((name) => cached.fields.has(name))) {
            return cached.meta;
        }
        const batch = this._getMetaBatch(resModel);
        batch.ids.add(resId);
        for (const name of names) {
            batch.fields.add(name);
        }
        const result = await batch.promise;
        return result[resId] || {};
    }

    /**
     * La tanda de metadata del modelo: el microtask corre cuando terminaron
     * de montarse las filas, así que para entonces ya tiene todos los
     * registros y todos los campos.
     */
    _getMetaBatch(resModel) {
        if (!this._metaBatches.has(resModel)) {
            const batch = { ids: new Set(), fields: new Set(), promise: null };
            batch.promise = Promise.resolve().then(async () => {
                this._metaBatches.delete(resModel);
                const ids = [...batch.ids];
                const fields = [...batch.fields];
                const result = await this.orm.call(
                    "base.company.dependent",
                    "get_company_dependent_meta_multi",
                    [resModel, ids, fields],
                );
                for (const id of ids) {
                    const key = this._key(resModel, id);
                    const entry = this._cache.get(key) || { fields: new Set(), meta: {} };
                    Object.assign(entry.meta, result[id] || {});
                    for (const name of fields) {
                        entry.fields.add(name);
                    }
                    this._cache.set(key, entry);
                }
                return result;
            });
            this._metaBatches.set(resModel, batch);
        }
        return this._metaBatches.get(resModel);
    }
}

export const companyDependentService = {
    dependencies: ["orm"],
    start(env, deps) {
        return new CompanyDependentService(env, deps);
    },
};

registry.category("services").add("company_dependent", companyDependentService);
