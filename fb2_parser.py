from bs4 import BeautifulSoup


class FB2Book:
    def __init__(self, filepath):
        self.filepath = filepath
        self.title = "Неизвестная книга"
        self.chapters = []  # Сюда сложим текст по главам

        self._parse()

    def _parse(self):
        print(f"📖 Открываю книгу: {self.filepath}...")

        with open(self.filepath, 'r', encoding='utf-8') as f:
            # lxml - самый быстрый парсер для XML
            soup = BeautifulSoup(f, 'xml')

            # 1. Достаем название
        title_tag = soup.find('book-title')
        if title_tag:
            self.title = title_tag.text

        print(f"Найдено название: {self.title}")

        # 2. Ищем тело книги
        body = soup.find('body')
        if not body:
            print("❌ Ошибка: Тело книги (body) не найдено!")
            return

        # 3. Разбиваем на секции (главы)
        # В FB2 главы лежат в тегах <section>
        sections = body.find_all('section', recursive=False)

        if not sections:
            # Бывает, что секций нет, просто текст. Тогда берем всё body.
            self.chapters.append(self._clean_text(body))
        else:
            for i, sec in enumerate(sections):
                # Ищем заголовок главы
                title_node = sec.find('title')
                chapter_name = title_node.text if title_node else f"Глава {i + 1}"

                # Достаем весь текст главы
                text_content = self._clean_text(sec)

                # Сохраняем, если текст не пустой
                if len(text_content) > 50:
                    self.chapters.append({
                        'title': chapter_name,
                        'text': text_content
                    })
                    print(f"   -> Обработана {chapter_name} ({len(text_content)} символов)")

    def _clean_text(self, element):
        """Вытаскивает чистый текст из тегов <p>"""
        paragraphs = element.find_all('p')
        # Соединяем параграфы через перенос строки
        return "\n\n".join([p.text.strip() for p in paragraphs])


# --- ТЕСТ ---
if __name__ == "__main__":
    # Укажите имя вашего файла!
    book = FB2Book("book.fb2")

    print(f"\nИтог: В книге '{book.title}' найдено {len(book.chapters)} глав.")

    if len(book.chapters) > 0:
        print("\n--- Пример текста из первой главы ---")
        print(book.chapters[0]['text'][:200] + "...")