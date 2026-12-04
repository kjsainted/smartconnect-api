import json
import os
import sys
from pathlib import Path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
import django
django.setup()
from django.apps import apps
from django.db import connection
models = []
for model in apps.get_models():
    if model._meta.app_label not in ("people", "housing", "entrances") and model._meta.label != "auth.User":
        continue
    fields = []
    for field in model._meta.fields:
        relation = getattr(field, "remote_field", None)
        fields.append({"name": field.name, "column": field.column, "type": field.db_type(connection),
            "pk":field.primary_key, "unique":field.unique, "null":field.null,
            "references": relation.model._meta.db_table if relation else None,
            "on_delete": getattr(relation.on_delete,"__name__",None) if relation else None})
    models.append({"name":model.__name__,"table":model._meta.db_table,"fields":fields,
        "constraints":[str(c) for c in model._meta.constraints]})
(root/"docs/schema.json").write_text(json.dumps(models,ensure_ascii=False,indent=2),encoding="utf-8")
print(len(models), "modelos exportados")
