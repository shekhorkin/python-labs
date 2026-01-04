class MiniLangTranslator:
    def __init__(self):
        self.indent_level = 0
        self.python_lines = []

    def indent(self):
        return "    " * self.indent_level

    def translate_line(self, line: str):
        line = line.strip()

        if not line:
            return

        # PRINT text
        if line.startswith("PRINT"):
            value = line[6:]
            if value.isdigit():
                self.python_lines.append(f"{self.indent()}print({value})")
            else:
                self.python_lines.append(f'{self.indent()}print("{value}")')

        # SET x = value
        elif line.startswith("SET"):
            _, rest = line.split("SET", 1)
            self.python_lines.append(f"{self.indent()}{rest.strip()}")

        # REPEAT n
        elif line.startswith("REPEAT"):
            count = line.split()[1]
            self.python_lines.append(f"{self.indent()}for _ in range({count}):")
            self.indent_level += 1

        # END
        elif line == "END":
            self.indent_level -= 1

        else:
            raise ValueError(f"Неизвестная команда: {line}")

    def translate(self, source_code: str) -> str:
        for line in source_code.splitlines():
            self.translate_line(line)

        return "\n".join(self.python_lines)


def main():
    source_code = """
SET x = 3
PRINT Start
REPEAT 3
PRINT Hello
PRINT x
END
PRINT End
"""

    translator = MiniLangTranslator()
    python_code = translator.translate(source_code)

    print("СГЕНЕРИРОВАННЫЙ PYTHON КОД")
    print(python_code)

    print("\nВЫПОЛНЕНИЕ КОДА")
    exec(python_code)


if __name__ == "__main__":
    main()
