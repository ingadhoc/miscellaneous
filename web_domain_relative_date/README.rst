.. |company| replace:: ADHOC SA

.. |company_logo| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-logo.png
   :alt: ADHOC SA
   :target: https://www.adhoc.com.ar

.. |icon| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-icon.png

.. image:: https://img.shields.io/badge/license-AGPL--3-blue.png
   :target: https://www.gnu.org/licenses/agpl
   :alt: License: AGPL-3

========================
Web Domain Relative Date
========================

Lets any user load relative dates in the domain editor, without debug mode:
custom filters, exception rules, automations, server actions and any other
place that uses the domain editor.

#. Date and datetime fields get four more operators: more than ... ago,
   in the last ..., in the next ... and more than ... from now. The
   condition reads as one phrase, e.g. "Order Date · more than ... ago · 10 ·
   days".
#. The domains are the ones Odoo already knows: "more than ... ago" is
   ``< today -10d``, "more than ... from now" is ``>= today +10d +1d``, and
   "in the last ..." / "in the next ..." are Odoo's relative range, which
   leaves today out. To include it, match "any" of the rules and add "Order
   Date · is in · Today".
#. Read mode and search facets show the condition as a phrase, e.g. "Order
   Date more than 10 days ago".

Installation
============

To install this module, you need to:

#. Only need to install the module

Configuration
=============

To configure this module, you need to:

#. There is nothing to configure.

Usage
=====

To use this module, you need to:

#. In a domain editor, choose a date field and one of the relative
   operators, then the amount and the unit.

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
