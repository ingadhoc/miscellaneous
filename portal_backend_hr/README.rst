.. |company| replace:: ADHOC SA

.. |company_logo| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-logo.png
   :alt: ADHOC SA
   :target: https://www.adhoc.com.ar

.. |icon| image:: https://raw.githubusercontent.com/ingadhoc/maintainer-tools/master/resources/adhoc-icon.png

.. image:: https://img.shields.io/badge/license-AGPL--3-blue.png
   :target: https://www.gnu.org/licenses/agpl
   :alt: License: AGPL-3

==================
Portal Backend HR
==================

Adds the "Create Portal Backend User" action to the Actions menu of Employees, in the form and in the list.

#. It creates a Portal Backend user for each selected employee, with the Advanced Portal accesses chosen in the wizard.
#. The user reuses the employee work contact, is linked to the employee and receives the portal invitation at the work email.
#. Employees that already have a user, whose work contact already has one, without a valid work email or whose work email is already the login of another user are skipped, and the wizard says why. Existing users are never converted.
#. Only users that can create users (Administration / Access Rights) see the action.

Installation
============

It is installed automatically with Employees and Portal Backend.

Configuration
=============

In Settings > Employees > Portal Backend Users, choose the accesses given by default to the users created from an employee.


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
