from robo.models import Product


def make_product(**kw) -> Product:
    base = dict(item_id="1", name="Organizador de gaveta", price=39.9, commission=0.2,
                sales=5000, rating=4.8, image_url="https://img/1.jpg",
                product_url="https://shopee.com.br/product/1/1", shop_name="Loja",
                niche="Casa e organização")
    base.update(kw)
    return Product(**base)
