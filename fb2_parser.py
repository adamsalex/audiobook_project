from bs4 import BeautifulSoup


class FB2Book:
    def __init__(self, filepath):
        self.filepath = filepath
        self.title = "Без названия"
        self.chapters = []
        self._parse()

    def _parse(self):
        print(f"📖 [Parser] Открываю: {self.filepath}")

        # Используем 'rb', чтобы BS4 сам определил кодировку (UTF-8 или Win-1251)
        with open(self.filepath, 'rb') as f:
            soup = BeautifulSoup(f, 'xml')  # Используем парсер lxml

        # 1. Название
        title_tag = soup.find('book-title')
        if title_tag:
            self.title = title_tag.text

        # 2. Ищем тело книги
        body = soup.find('body')
        if not body:
            print("❌ [Parser] Тело книги (body) не найдено!")
            return

        # 3. Ищем секции (главы)
        sections = body.find_all('section', recursive=False)

        if sections:
            # СТАНДАРТНЫЙ ВАРИАНТ (есть главы)
            print(f"✅ [Parser] Найдено глав (секций): {len(sections)}")
            for i, sec in enumerate(sections):
                title_node = sec.find('title')
                chapter_name = title_node.text.strip() if title_node else f"Глава {i + 1}"
                text_content = self._clean_text(sec)

                if len(text_content) > 10:
                    self.chapters.append({'title': chapter_name, 'text': text_content})
        else:
            # ПЛАН Б (нет глав, текст просто кучей)
            print("⚠️ [Parser] Секций не найдено. Читаю как одну главу.")
            text_content = self._clean_text(body)
            if len(text_content) > 10:
                self.chapters.append({'title': 'Текст книги', 'text': text_content})

    def _clean_text(self, element):
        # Ищем все параграфы
        paragraphs = element.find_all('p')
        # Если параграфов нет, берем просто весь текст
        if not paragraphs:
            return element.text.strip()
        return "\n\n".join([p.text.strip() for p in paragraphs if p.text])