
class ParseError(Exception):
    """Ошибка синтаксического анализа."""

    def __init__(self, position, message):
        self.position = position
        self.message = message
        super().__init__(message)


class MatrixExpressionParser:
    """
    Синтаксический анализатор скобочной записи произведения матриц.
    Грамматика: E->A|B|...|Z|(EE)
    """

    def __init__(self, expression):
        self.expression = expression
        self.position = 0

    def current_char(self):
        """Возвращает текущий символ или None, если строка закончилась."""
        if self.position < len(self.expression):
            return self.expression[self.position]
        return None

    def parse_expression(self):
        """Рекурсивно разбирает одно выражение E."""

        char = self.current_char()

        # Случай 1: выражение представляет собой одну матрицу.
        if char is not None and 'A' <= char <= 'Z':
            self.position += 1
            return

        # Случай 2: выражение представляет собой произведение (EE).
        elif char == '(':
            # Считываем открывающую скобку.
            self.position += 1

            # Разбираем первый операнд.
            self.parse_expression()

            # Разбираем второй операнд.
            self.parse_expression()

            # Проверяем закрывающую скобку.
            if self.current_char() != ')':
                self.raise_error("ожидалась закрывающая скобка ')'")

            self.position += 1
            return

        # Остальные символы недопустимы.
        else:
            self.raise_error(
                "ожидалась заглавная латинская буква (A-Z) "
                "или открывающая скобка '('"
            )

    def raise_error(self, message):
        """Формирует ошибку с указанием позиции."""
        raise ParseError(self.position, message)

    def parse(self):
        """Проверяет всю входную строку."""

        if not self.expression:
            self.raise_error("пустая строка не является выражением")

        self.parse_expression()

        # После разбора выражения не должно оставаться символов.
        if self.position != len(self.expression):
            self.raise_error(
                "обнаружены лишние символы после завершения выражения"
            )


def analyze(expression):
    """Выполняет синтаксический анализ введённой строки."""

    parser = MatrixExpressionParser(expression)
    
    try:
        parser.parse()
        print("\nРезультат: запись корректна.")

    except ParseError as error:
        position = error.position + 1

        if error.position >= len(expression):
            location = "конец строки"
        else:
            location = f"символ '{expression[error.position]}'"

        print("\nРезультат: синтаксическая ошибка.")
        print(f"Причина: {error.message}.")
        print(f"Позиция: {position} ({location}).")

    except RecursionError:
        print("\nОшибка: слишком большая глубина вложенности.")


def main():
    print("Проверка скобочной записи произведения матриц")

    print("\nЗадача:")
    print(
        "Проверить правильность скобочной записи порядка "
        "вычисления ассоциативного произведения матриц."
    )

    print("\nПравила записи:")
    print("1. Матрицы обозначаются заглавными латинскими буквами A-Z.")
    print("2. Произведение двух выражений заключается в скобки.")
    print("3. Каждое выражение может быть отдельной матрицей")
    print("   или другим произведением.")
    print("4. Вложенность скобок не ограничена.")
    print("5. Пробелы в выражении не допускаются.")

    print("\nПримеры правильных записей:")
    print("   A")
    print("   (AB)")
    print("   (A(BC))")
    print("   ((AB)C)")
    print("   ((AB)(CD))")

    print("\nПримеры неправильных записей:")
    print("   AB       - отсутствуют скобки")
    print("   (A)      - только один операнд")
    print("   (ABC)    - три операнда")
    print("   (A(BC)   - отсутствует закрывающая скобка")
    print("   (Ab)     - строчная буква")

    print("\nВведите выражение для анализа.")
    print("Для завершения программы введите 'выход'.")

    while True:
        expression = input("\nВыражение: ")

        if expression.lower() == "выход":
            print("\nРабота программы завершена.")
            break

        analyze(expression)

        answer = input("\nПроверить другое выражение? (да/нет): ")
        
        if answer.strip().lower() not in ("да", "д", "yes", "y"):
            print("\nРабота программы завершена.")
            break


if __name__ == "__main__":
    main()
