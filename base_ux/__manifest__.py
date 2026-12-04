##############################################################################
#
#    Copyright (C) 2019  ADHOC SA  (http://www.adhoc.com.ar)
#    All Rights Reserved.
#
#    This program is free software: you can redistribute it and/or modify
#    it under the terms of the GNU Affero General Public License as
#    published by the Free Software Foundation, either version 3 of the
#    License, or (at your option) any later version.
#
#    This program is distributed in the hope that it will be useful,
#    but WITHOUT ANY WARRANTY; without even the implied warranty of
#    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#    GNU Affero General Public License for more details.
#
#    You should have received a copy of the GNU Affero General Public License
#    along with this program.  If not, see <http://www.gnu.org/licenses/>.
#
##############################################################################
{
    "name": "Base UX",
    "version": "19.0.1.10.0",
    "category": "Base",
    "sequence": 14,
    "summary": "",
    "author": "ADHOC SA",
    "website": "www.adhoc.com.ar",
    "license": "AGPL-3",
    "images": [],
    "depends": [
        "base",
        "contacts",
        "mail",  # depends on mail for tracking on fields
    ],
    "data": [
        "views/ir_actions_act_window_view.xml",
        "views/mail_template_view.xml",
        "views/res_company_view.xml",
        "views/base_partner_merge_view.xml",
        "views/mail_activity_schedule_view.xml",
        "views/mail_activity_view.xml",
        "views/res_partner_views.xml",
    ],
<<<<<<< cca425a4fea2e5ef9d34d3c24477603ad5315673
    "assets": {
        "web.assets_backend": [
            "base_ux/static/src/model_field_selector/model_field_selector.xml",
        ],
    },
||||||| 7ea4e2eb9d72e320f2bb677466ccf90387f4ba74
=======
    "assets": {
        "web.assets_backend": [
            "base_ux/static/src/core/errors/session_expired_download_handler.js",
        ],
    },
>>>>>>> e9fd695114c65000529fe1c58396620961855d50
    "demo": [],
    "test": [],
    "installable": True,
    "auto_install": False,
    "application": False,
}
