==========================
Html Company Dependent UX
==========================

Extiende el widget de ``base_company_dependent`` a los campos ``Html`` que
dependen de la compañía.

.. contents::
   :local:

Problema que resuelve
=====================

``base_company_dependent`` engancha el ícono de edificio componente por
componente. ``HtmlField`` no vive en ``web`` sino en ``html_editor``, así que
sumarlo al módulo base le agregaría esa dependencia a un módulo que solo
necesita ``base`` y ``web``. Este puente carga la dependencia y aplica el
mismo mixin que el resto de los tipos de campo.

Se instala solo cuando están ``base_company_dependent`` y ``html_editor``
(``auto_install``), igual que ``product_company_dependent``.

Solución
========

El ícono en el formulario
--------------------------

* Patch sobre ``HtmlField`` con ``makeCDPatch()``, el mismo factory que usan
  los demás tipos.
* Plantilla ``html_company_dependent.HtmlField``, que llama a la original
  (``html_editor.HtmlField``) y la envuelve con el botón del widget. No copia
  el markup del editor: cambia entre versiones.

El editor en el diálogo
------------------------

La celda ``Html`` del diálogo «Valores por compañía» es el editor de Odoo
(``Wysiwyg`` con ``MAIN_PLUGINS``), con su barra flotante: negrita, cursiva,
listas, enlaces. Una por compañía, con el alto acotado y scroll propio.

Reemplaza a la plantilla ``base_company_dependent.CompanyDependentHtmlCell``,
que sin este módulo edita el código fuente en un ``textarea``.

Dos cosas que el editor necesita y no son obvias:

* El contenido entra como ``markup()``. Un string pelado lo dibuja **como
  texto**, y lo guardado vuelve escapado.
* ``getRecordInfo`` en la configuración. Lo leen los plugins de medios,
  enlaces y ChatGPT; sin él el editor explota al destruirse.

Lo que la persona escribe vive adentro del editor y se vuelca a los cambios
pendientes del diálogo al salir de la celda, y de nuevo antes de guardar:
escribir en el estado en cada tecla redibuja la tabla entera.

Dependencias
============

* ``base_company_dependent``
* ``html_editor``

Licencia
========

AGPL-3. Ver ``LICENSE`` para más detalles.
