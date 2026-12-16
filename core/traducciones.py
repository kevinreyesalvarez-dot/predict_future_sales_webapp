"""Traducción al español de las categorías de producto de 1C Company.

Los nombres originales están en ruso. Las categorías se muestran en
español; las tiendas y productos conservan su nombre ruso junto a su ID.
"""

CATEGORIAS_ES: dict[str, str] = {
    "PC - Гарнитуры/Наушники": "PC - Auriculares / diademas",
    "Аксессуары - PS2": "Accesorios - PS2",
    "Аксессуары - PS3": "Accesorios - PS3",
    "Аксессуары - PS4": "Accesorios - PS4",
    "Аксессуары - PSP": "Accesorios - PSP",
    "Аксессуары - PSVita": "Accesorios - PSVita",
    "Аксессуары - XBOX 360": "Accesorios - XBOX 360",
    "Аксессуары - XBOX ONE": "Accesorios - XBOX ONE",
    "Билеты (Цифра)": "Boletos (digital)",
    "Доставка товара": "Envío de productos",
    "Игровые консоли - PS2": "Consolas - PS2",
    "Игровые консоли - PS3": "Consolas - PS3",
    "Игровые консоли - PS4": "Consolas - PS4",
    "Игровые консоли - PSP": "Consolas - PSP",
    "Игровые консоли - PSVita": "Consolas - PSVita",
    "Игровые консоли - XBOX 360": "Consolas - XBOX 360",
    "Игровые консоли - XBOX ONE": "Consolas - XBOX ONE",
    "Игровые консоли - Прочие": "Consolas - Otras",
    "Игры - PS2": "Juegos - PS2",
    "Игры - PS3": "Juegos - PS3",
    "Игры - PS4": "Juegos - PS4",
    "Игры - PSP": "Juegos - PSP",
    "Игры - PSVita": "Juegos - PSVita",
    "Игры - XBOX 360": "Juegos - XBOX 360",
    "Игры - XBOX ONE": "Juegos - XBOX ONE",
    "Игры - Аксессуары для игр": "Juegos - Accesorios para juegos",
    "Игры Android - Цифра": "Juegos Android - Digital",
    "Игры MAC - Цифра": "Juegos MAC - Digital",
    "Игры PC - Дополнительные издания": "Juegos PC - Ediciones adicionales",
    "Игры PC - Коллекционные издания": "Juegos PC - Ediciones de colección",
    "Игры PC - Стандартные издания": "Juegos PC - Ediciones estándar",
    "Игры PC - Цифра": "Juegos PC - Digital",
    "Карты оплаты (Кино, Музыка, Игры)":
        "Tarjetas de pago (cine, música, juegos)",
    "Карты оплаты - Live!": "Tarjetas de pago - Live!",
    "Карты оплаты - Live! (Цифра)": "Tarjetas de pago - Live! (digital)",
    "Карты оплаты - PSN": "Tarjetas de pago - PSN",
    "Карты оплаты - Windows (Цифра)": "Tarjetas de pago - Windows (digital)",
    "Кино - Blu-Ray": "Cine - Blu-Ray",
    "Кино - Blu-Ray 3D": "Cine - Blu-Ray 3D",
    "Кино - Blu-Ray 4K": "Cine - Blu-Ray 4K",
    "Кино - DVD": "Cine - DVD",
    "Кино - Коллекционное": "Cine - De colección",
    "Книги - Артбуки, энциклопедии": "Libros - Artbooks, enciclopedias",
    "Книги - Аудиокниги": "Libros - Audiolibros",
    "Книги - Аудиокниги (Цифра)": "Libros - Audiolibros (digital)",
    "Книги - Аудиокниги 1С": "Libros - Audiolibros 1C",
    "Книги - Бизнес литература": "Libros - Negocios",
    "Книги - Комиксы, манга": "Libros - Cómics, manga",
    "Книги - Компьютерная литература": "Libros - Informática",
    "Книги - Методические материалы 1С": "Libros - Material metodológico 1C",
    "Книги - Открытки": "Libros - Postales",
    "Книги - Познавательная литература": "Libros - Divulgación",
    "Книги - Путеводители": "Libros - Guías de viaje",
    "Книги - Художественная литература": "Libros - Ficción",
    "Книги - Цифра": "Libros - Digital",
    "Музыка - CD локального производства": "Música - CD producción local",
    "Музыка - CD фирменного производства": "Música - CD de sello",
    "Музыка - MP3": "Música - MP3",
    "Музыка - Винил": "Música - Vinilo",
    "Музыка - Музыкальное видео": "Música - Video musical",
    "Музыка - Подарочные издания": "Música - Ediciones de regalo",
    "Подарки - Атрибутика": "Regalos - Artículos promocionales",
    "Подарки - Гаджеты, роботы, спорт": "Regalos - Gadgets, robots, deporte",
    "Подарки - Мягкие игрушки": "Regalos - Peluches",
    "Подарки - Настольные игры": "Regalos - Juegos de mesa",
    "Подарки - Настольные игры (компактные)":
        "Regalos - Juegos de mesa (compactos)",
    "Подарки - Открытки, наклейки": "Regalos - Postales, calcomanías",
    "Подарки - Развитие": "Regalos - Juegos didácticos",
    "Подарки - Сертификаты, услуги": "Regalos - Certificados, servicios",
    "Подарки - Сувениры": "Regalos - Souvenirs",
    "Подарки - Сувениры (в навеску)": "Regalos - Souvenirs (colgantes)",
    "Подарки - Сумки, Альбомы, Коврики д/мыши":
        "Regalos - Bolsas, álbumes, alfombrillas",
    "Подарки - Фигурки": "Regalos - Figuras",
    "Программы - 1С:Предприятие 8": "Programas - 1C:Empresa 8",
    "Программы - MAC (Цифра)": "Programas - MAC (digital)",
    "Программы - Для дома и офиса": "Programas - Hogar y oficina",
    "Программы - Для дома и офиса (Цифра)":
        "Programas - Hogar y oficina (digital)",
    "Программы - Обучающие": "Programas - Educativos",
    "Программы - Обучающие (Цифра)": "Programas - Educativos (digital)",
    "Служебные": "Servicio interno",
    "Служебные - Билеты": "Servicio interno - Boletos",
    "Чистые носители (шпиль)": "Medios vírgenes (en husillo)",
    "Чистые носители (штучные)": "Medios vírgenes (por unidad)",
    "Элементы питания": "Baterías",
}

TIPOS_CATEGORIA_ES: dict[str, str] = {
    "Игры": "Juegos", "Кино": "Cine", "Музыка": "Música",
    "Подарки": "Regalos", "Программы": "Programas", "Книги": "Libros",
    "Аксессуары": "Accesorios", "Игровые консоли": "Consolas",
    "Карты оплаты": "Tarjetas de pago", "Чистые носители": "Medios vírgenes",
    "Элементы питания": "Baterías", "Служебные": "Servicio interno",
    "Доставка товара": "Envío", "Билеты": "Boletos", "PC": "Accesorios PC",
}


def traducir_categoria(nombre: str) -> str:
    """Traduce el nombre de una categoría; si no se conoce, lo conserva.

    Args:
        nombre: Nombre original en ruso.

    Returns:
        Nombre en español o el original.
    """
    return CATEGORIAS_ES.get(nombre, nombre)


def traducir_tipo(tipo: str) -> str:
    """Traduce el tipo de categoría (texto antes del guion).

    Args:
        tipo: Tipo de categoría en ruso.

    Returns:
        Tipo en español o el original.
    """
    return TIPOS_CATEGORIA_ES.get(tipo, tipo)
