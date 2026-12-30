{
    "name": "ERP Project Student",
    "version": "19.0.1.0.0",
    "summary": "Project management extensions for CNPM coursework",
    "category": "Services/Project",
    "license": "LGPL-3",

    "depends": [
        "base",
        "project",
    ],

    "data": [
        "security/ir.model.access.csv",
        "views/student_blocker_wizard_views.xml",
        "views/project_task_views.xml",
        "views/project_milestone_acceptance_views.xml",
    ],

    "installable": True,
    "application": False,
    "auto_install": False,
}