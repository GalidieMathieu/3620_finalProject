"""Read-only local contract test. Requires jsonschema; never accesses sources/database."""
import json,pathlib
from jsonschema import Draft202012Validator,ValidationError
base=pathlib.Path(__file__).resolve().parent
schema=json.loads((base/'dataset.schema.json').read_text());Draft202012Validator.check_schema(schema)
v=Draft202012Validator(schema);fixture=json.loads((base/'synthetic_fixture.json').read_text());v.validate(fixture)
bad=dict(fixture);bad['sha256']='invalid'
try:v.validate(bad)
except ValidationError:print('PASS: synthetic fixture accepted; invalid checksum rejected')
else:raise AssertionError('invalid fixture accepted')
