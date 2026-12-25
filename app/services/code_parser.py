
from tree_sitter_language_pack import get_parser


def parse_python_file(source_code: str):
    parser = get_parser("python")
    source_bytes = source_code.encode("utf8")
    tree = parser.parse(source_bytes)
    root = tree.root_node

    result = {
        "classes": [],
        "functions": [],
        "imports": []
    }

    def get_text(node):
        return source_bytes[node.start_byte:node.end_byte].decode("utf8")

    def extract_class(node):
        name_node = node.child_by_field_name("name")

        class_data = {
            "name": get_text(name_node),
            "methods": []
        }

        body = node.child_by_field_name("body")

        if body:
            for child in body.named_children:
                if child.type == "function_definition":
                    method_name = child.child_by_field_name("name")
                    if method_name:
                        class_data["methods"].append(get_text(method_name))

        result["classes"].append(class_data)

    def traverse(node):
        if node.type == "class_definition":
            extract_class(node)
            return

        if node.type == "function_definition":
            name_node = node.child_by_field_name("name")
            if name_node:
                result["functions"].append(get_text(name_node))
            return

        if node.type in {"import_statement", "import_from_statement"}:
            result["imports"].append(get_text(node))
            return

        for child in node.named_children:
            traverse(child)

    traverse(root)

    return result
