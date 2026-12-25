# Luau Dependency Viewer

Explore a folder of Luau scripts in a local HTML report. Pick a file to see callers on the left and dependencies on the right. Click either side to follow the path. Python 3.10+ only.

```sh
python3 viewer.py example
python3 viewer.py /path/to/src --json --strict
python3 -m unittest
```

Open reports/index.html after the first command. Use --output path.html for a separate report. Strict mode exits 1 for unresolved imports or cycles. Invalid input exits 2.

Use a root whose folders mirror the Roblox instance tree. Foo/init.luau represents Foo, and .client or .server suffixes are removed when matching paths. Recognizes parenthesized require calls with direct script.Parent or game paths and simple ./, ../, @self/ and @game/ string paths. Never runs scanned scripts.

This is a lexical scan. It does not model custom Rojo remappings, aliases, shadowed require functions, computed paths, or arbitrary Luau syntax. Dynamic expressions are reported when detected. Cycles show DFS back-edge paths rather than every possible cycle. Generated reports contain paths and unresolved expressions, so review before sharing.
