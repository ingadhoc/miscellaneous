.. |company| replace:: ADHOC SA

.. |company_logo| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-logo.png
   :alt: ADHOC SA
   :target: https://www.adhoc.com.ar

.. |icon| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-icon.png

.. image:: https://img.shields.io/badge/license-AGPL--3-blue.png
   :target: https://www.gnu.org/licenses/agpl
   :alt: License: AGPL-3

============================
Account Company Dependent UX
============================

Warns, in the per-company values dialog of ``base_company_dependent``, that a
*Credit Limit* set for a company that does not use credit limits is going to be
ignored.

The dialog lets you give a partner a different credit limit in every company
without switching company. A company only checks that limit when *Credit Limit*
is enabled in its accounting settings; where it is not, Odoo hides the field on
the partner form and never reads the value. The value is still saved, so
without the warning nothing says it does nothing.

The warning shows up in three places: an icon next to the cell, a notice at the
bottom of the dialog, and the message after saving. It never blocks the save.

Installation
============

The module installs automatically wherever ``base_company_dependent`` and
``account`` are installed.

Configuration
=============

Nothing to configure. The warning follows *Credit Limit* in
Accounting ‣ Configuration ‣ Settings of each company.

Usage
=====

Open a partner in a company that uses credit limits and press the building icon
next to *Credit Limit*.

.. image:: https://odoo-community.org/website/image/ir.attachment/5784_f2813bd/datas
   :alt: Try me on Runbot
   :target: http://runbot.adhoc.com.ar/

Bug Tracker
===========

Bugs are tracked on `GitHub Issues
<https://github.com/ingadhoc/miscellaneous/issues>`_. In case of trouble, please
check there if your issue has already been reported. If you spotted it first,
help us smashing it by providing a detailed and welcomed feedback.

Credits
=======

Images
------

* |company| |icon|

Contributors
------------

Maintainer
----------

|company_logo|

This module is maintained by the |company|.

To contribute to this module, please visit https://www.adhoc.com.ar.
