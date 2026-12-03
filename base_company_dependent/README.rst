==========================
Base Company Dependent UX
==========================

Mejora la UX de los campos ``company_dependent`` en Odoo 19, replicando el
paradigma del *Asistente de Traducciones* (``fa-globe``), pero para valores
multicompañía.

.. contents::
   :local:

Problema que resuelve
=====================

En Odoo 18/19 los campos ``company_dependent`` ya no usan ``ir.property``; los
valores se almacenan como una columna JSONB dentro de la misma tabla del modelo
(ej. ``{"1": 45, "2": false}``). El ORM resuelve y devuelve el valor ya
computado para la compañía activa, por lo que el usuario desconoce si está
viendo:

* **Un valor específico** → clave ``company_id`` presente en el JSON.
* **El fallback global** → sin clave para esa compañía; se usa ``ir.default``.

Esto genera confusión al editar: el usuario puede modificar accidentalmente el
valor de *todas* las compañías (el default) pensando que solo toca la suya.

Adicionalmente, hay dos casos especiales donde el almacenamiento no es JSONB
directo:

* **Campos ``related``** (típicos en ``res.config.settings`` con
  ``related='company_id.xxx'``) → el valor real vive en ``res.company``.
* **Campos ``computed``/``inverse``** (ej. ``standard_price`` en
  ``product.template``, cuyo valor vive en ``product.product``; ese caso lo
  resuelve el módulo puente ``product_company_dependent``).

El widget soporta los tres casos detectando automáticamente la estrategia.

Solución
========

Indicador visual en el formulario
----------------------------------

* **Ícono** ``fa-building-o`` a la derecha del campo, color **primario** (azul)
  cuando hay valor específico para la compañía activa, **gris** cuando es
  fallback.
* El texto del campo se renderiza en **gris/muted** cuando es el fallback.

Asistente multicompañía (Modal)
---------------------------------

Al pulsar el ícono se abre un diálogo con una tabla jerárquica (hasta 3
niveles: padre → hija → nieta) de todas las compañías accesibles para el
usuario (``env.companies``):

* **Editar** valores por compañía sin cambiar de sesión.
* **Reset** restaura el fallback global (elimina la clave del JSON).
* **Copy to children** propaga el valor de una compañía padre a sus hijas
  accesibles (salta las que no pasan validaciones de compañía).
* Indicadores visuales por nivel y badge ``Specific``/``Default``.

El botón solo aparece cuando el usuario tiene más de una compañía: con una
sola no hay nada que gestionar por compañía, igual que el indicador del core.

Celdas de solo lectura
'''''''''''''''''''''''

Una compañía puede no gestionar el valor: una sucursal cuyo costo es el de su
casa matriz, por ejemplo. Esas celdas se muestran con su valor y un candado,
no se pueden editar, ni copiar, ni resetear, y el backend también rechaza la
escritura si llega por RPC.

Lo decide el hook ``_is_company_value_readonly(field, record, company)``, que
en el módulo base responde por el ``readonly`` del campo. Un módulo puente lo
sobreescribe para contestar por compañía.

Diferencia clave Vaciar vs. Reset
''''''''''''''''''''''''''''''''''

+--------+------------------------------------+------------------+
| Acción | JSON resultante                    | Badge de estado  |
+========+====================================+==================+
| Vaciar | ``{"2": false}``                   | Específico       |
+--------+------------------------------------+------------------+
| Reset  | ``{}`` (clave eliminada)           | Por Defecto      |
+--------+------------------------------------+------------------+

**Reset en ORM-mode:** cuando el target real no es un campo JSONB nativo
(p. ej. una columna propia de ``res.company`` expuesta como ``related`` desde
``res.config.settings``) no hay valor por defecto al que volver — cada
compañía es su propio registro. En esos casos el diálogo no muestra *Reset*.

Tipos de campo soportados
==========================

El widget se inyecta automáticamente en los siguientes tipos de campo cuando
``company_dependent=True``:

* ``Many2one``
* ``Char``
* ``Integer``
* ``Float``
* ``Monetary``
* ``Boolean``
* ``Selection``
* ``Date`` / ``DateTime``
* ``Text``
* ``Html`` (vía el módulo puente ``html_company_dependent``, que se instala
  solo: ``HtmlField`` vive en ``html_editor`` y este módulo depende solo de
  ``base`` y ``web``)

En el diálogo, un ``Text`` se edita en un ``textarea`` y un ``Html`` en el
editor de Odoo, con su barra flotante: negrita, cursiva, listas, enlaces.
El editor lo pone ``html_company_dependent``; sin ese módulo la celda del
``Html`` queda como ``textarea`` con el código fuente.

También aplica por *opt-in* explícito vía
``options="{'company_dependent_mode': 'orm'}"`` para campos computed/related
que exponen comportamiento company-dependent vía el ORM (sin columna JSONB).

Integración con ``res.config.settings``
========================================

El ícono ``fa-building-o`` que Odoo renderiza automáticamente en
``<setting company_dependent="1">`` se reemplaza por el botón interactivo del
widget. Funciona tanto cuando el campo es el primer hijo del ``<setting>``
(caso común) como cuando está envuelto en un ``<div>`` con ``<label>`` previo
(detección por DOM del primer campo visible).

En ajustes el ícono no indica valor específico o por defecto: los valores
viven en columnas de ``res.company``, sin fallback global. Si el campo no se
puede resolver a un registro real (p. ej. un ``config_parameter`` o un campo
propio del asistente de ajustes), el diálogo avisa que se edite cambiando de
compañía en lugar de guardar en el registro transitorio.

El botón **no guarda la pantalla de ajustes** antes de abrir el diálogo: un
``save()`` del registro transitorio escribiría en ``res.company`` los
``related`` editados y dejaría sin aplicar el resto (parámetros del sistema,
grupos, módulos), que solo corre el *Guardar* de la pantalla. Si hay cambios
sin guardar, el botón avisa que el diálogo no los aplica.

Modo claro y oscuro
====================

Los estilos del diálogo usan variables CSS Bootstrap 5.3+ dark-aware
(``--bs-tertiary-bg``, ``--bs-secondary-bg``, ``--bs-emphasis-color-rgb``),
por lo que el contraste se mantiene correctamente en ambos temas.

Arquitectura técnica
====================

Backend (``base.company.dependent`` AbstractModel)
---------------------------------------------------

* ``get_company_dependent_values(res_model, res_id, field_name, mode=None)``
  → valores por compañía con jerarquía. ``mode`` auto-detecta ``'json'`` vs
  ``'orm'``.
* ``set_company_dependent_values(res_model, res_id, field_name, values_dict,
  mode=None)`` → escribe valores; soporta ``"RESET"`` para eliminar la clave
  del JSON.
* ``get_company_dependent_meta(res_model, res_id, field_names=None)``
  → ``{field_name: is_specific}`` (incluye campos computed con
  ``depends_context('company')``). Sin ``field_names`` responde por todos los
  campos CD del modelo; el cliente pide solo los que la vista dibuja.
* ``get_company_dependent_meta_multi(res_model, res_ids, field_names=None)``
  → lo mismo para varios registros, ``{res_id: {field_name: is_specific}}``,
  en una sola query: es lo que pide una lista, que si no pagaría una llamada
  por fila.
* ``_detect_field_strategy(res_model, field_name)``
  → decide ``'json'`` (CD nativo + store) vs ``'orm'`` (computed/related
  vía ``with_company``).
* ``_resolve_orm_target(res_model, res_id, field_name)``
  → para campos no-JSON, resuelve al modelo/registro real donde escribir:

  * ``res.config.settings`` con ``related='company_id.xxx'`` →
    ``res.company`` directo.
  * Otros módulos lo extienden: ``product_company_dependent`` resuelve
    ``product.template.standard_price`` con variante única a
    ``product.product``.

  El destino resuelto tiene que ser ``res.company`` o un campo que varíe con
  la compañía; si no, el diálogo se niega a abrir. Un ``related`` que pasa por
  un Many2one que no es la compañía, o cuya cadena cruza un One2many, termina
  en un único registro: escribirlo una vez por compañía dejaría solo la
  última.

Frontend (OWL)
---------------

* **Servicio** ``company_dependent``: caché por registro y campo. Las
  preguntas del mismo tick —cada campo de cada fila de una lista— se juntan
  en una sola llamada a ``get_company_dependent_meta_multi``.
* **Patches** sobre ``Many2OneField``, ``CharField``, ``IntegerField``,
  ``FloatField``, ``MonetaryField``, ``BooleanField``, ``SelectionField``,
  ``DateTimeField`` y ``TextField`` (vía ``fields_patch.js``): inyectan
  ``CompanyDependentButton`` y aplican la clase ``o_cd_fallback``. El factory
  ``makeCDPatch()`` se exporta para que ``html_company_dependent`` patchee
  ``HtmlField`` con el mismo mixin.
* **Patch** sobre ``Setting`` / ``SearchableSetting`` (``settings_patch.js``):
  reemplaza el icono estático por el botón interactivo en
  ``res.config.settings``.
* **``CompanyDependentButton``**: botón con tooltip dinámico, abre el
  diálogo.
* **``CompanyDependentDialog``**: tabla jerárquica con AutoComplete /
  SelectMenu / inputs según el tipo de campo, soporte de Copy-to-children
  y Reset.

Instalación
===========

.. code-block:: bash

   # Instalar desde la interfaz de Odoo o con:
   odoo-bin -d <db> -i base_company_dependent

Dependencias
============

* ``base``
* ``web``

Licencia
========

AGPL-3. Ver ``LICENSE`` para más detalles.
