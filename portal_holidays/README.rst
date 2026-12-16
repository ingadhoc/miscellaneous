.. |company| replace:: ADHOC SA

.. |company_logo| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-logo.png
   :alt: ADHOC SA
   :target: https://www.adhoc.com.ar

.. |icon| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-icon.png

.. image:: https://img.shields.io/badge/license-AGPL--3-blue.png
   :target: https://www.gnu.org/licenses/agpl
   :alt: License: AGPL-3

================
Portal Holidays
================

This module adds a new group that allows the portal backend user to manage its own time off.

#. This module creates the necessary groups to be able to give permissions to a portal user for time off, but the installation of the module alone does nothing, it is then necessary to choose the portal group that includes this functionality and add these groups as inheritance.
#. When the time off approver, the manager or the HR responsible of an employee changes, the approval activities of their pending time off and allocation requests move to whoever has to approve them now.
#. Users of the "Portal Backend: Holidays" group get their own "My Time Off" and "My Allocations" menus, and can only read, create and modify the time off requests and allocations of their own employee, with the same rules as an internal employee.
#. They get the "Overview" menu, where they see the time off of their coworkers without its type or description.
#. They can also read the contact of their manager and only see the calendar events they attend.

Installation
============

Only install the module.

Configuration
=============

There is nothing to configure.

Usage
=====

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
