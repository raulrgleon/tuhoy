import json
import unittest
from unittest.mock import patch
import daily_edition as daily
import writer
import x_posts
import social_copy
import buffer_extra_channels as extra
import instagram_posts as ig
import tiktok_posts as tt
import whatsapp_channel as wa

TITLE = "Quito abre cinco bibliotecas públicas este sábado"
POST = dict(id="1", title=TITLE, custom_excerpt="En Quito la entrada será gratis desde las 10.", seccion="Cultura", url="https://tuhoy.com/bibliotecas/")
ROW = dict(id="1", texto=TITLE, facebook="La entrada será gratis en Quito.", threads="¿A qué hora abren en Quito? A las 10.", instagram="Cinco bibliotecas nuevas en Quito.", video="Quito abre cinco bibliotecas.", boletin=True)


class VoiceTests(unittest.TestCase):
    def test_prompt(self):
        self.assertIn("La firma de TuHoy", writer.read_prompt("voice.md"))
        self.assertIn("source_mismatch", writer.read_prompt("draft.md"))
        self.assertIn("boletin", writer.read_prompt("tweets.md"))

    def test_channels(self):
        item = social_copy.build(POST, ROW, True)
        self.assertIn("Suscríbete", item["facebook"])
        self.assertIn(ROW["threads"], extra.payload("threads","test",item)["text"])
        self.assertIn(ROW["instagram"], ig.caption(item))
        self.assertIn(ROW["video"], tt.description_of(item))
        self.assertIn(POST["custom_excerpt"],extra.payload("youtube","test",item,"https://tuhoy.com/content/media/a.mp4")["text"])
        self.assertIn(TITLE, wa.pie(item))
        self.assertEqual(x_posts.full_text(item,False), TITLE)

    def test_no_pressure(self):
        for title in ["Hospital sin camas", "ICE detiene a una persona", "Muere una mujer"]:
            item = social_copy.build(dict(POST,title=title),ROW,True)
            self.assertNotIn("Suscríbete",item["facebook"])

    def test_bad_hooks(self):
        for text in ["Hay 40 bibliotecas", "No podrás creer lo que pasó", "https://example.org", "Urgente", "Síguenos"]:
            self.assertFalse(social_copy.clean(text,TITLE,230))

    def test_one_invitation(self):
        response = json.dumps(dict(tweets=[ROW,dict(ROW,id="2")]))
        with patch.object(social_copy,"render",return_value=ROW), patch.object(writer,"config",return_value={"mock":True}), patch.object(writer,"chat",return_value=response):
            items=x_posts.compose([POST,dict(POST,id="2")],2)
        self.assertEqual(sum("Suscríbete" in t["facebook"] for t in items),1)

    def test_contrast(self):
        primary=dict(name="Uno",url="https://uno.example/a",text=TITLE+" La entrada al recinto será gratuita durante la jornada."*20)
        other=dict(source="Dos",title=TITLE,url="https://dos.example/b")
        item=dict(title=TITLE,contrast=other)
        with patch.object(daily,"extract_article",return_value=TITLE+" Los edificios se distribuyen por los barrios del norte."*20):
            self.assertEqual(daily.contrast_source(item,primary)["name"],"Dos")
            self.assertIsNone(daily.contrast_source(dict(item,contrast=dict(other,url="https://www.uno.example/b")),primary))
            self.assertIsNone(daily.contrast_source(dict(item,contrast=dict(other,title="Otra noticia completamente distinta")),primary))
        with patch.object(daily,"extract_article",return_value=primary["text"]):
            self.assertIsNone(daily.contrast_source(item,primary))

    def test_alternate(self):
        art=dict(headline="700 vuelos cancelados y 10.000 demoras",alternate_headline="Las tormentas dejan 700 vuelos cancelados en EE. UU.",deck="Varias rutas siguen cortadas.",body="Se contaron 700 cancelaciones y 10.000 retrasos.\\n\\n"+"Datos "*120)
        with patch.object(writer,"draft_pass",return_value=art),patch.object(writer,"edit_pass",return_value=art),patch.object(writer,"factcheck_pass",return_value=[]) as check:
            writer.write_article([dict(name="Uno",url="https://uno.example")],cfg=dict(factcheck=True,provider="mock",model="test"),log=lambda x:None)
            self.assertEqual(check.call_args.args[2]["headline"],art["alternate_headline"])

    def test_precision(self):
        a = dict(headline="Hay 10.000 demoras", deck="Vuelos", body="Hay cerca de 10.000 demoras.")
        self.assertTrue(writer.lost_qualifier(a))
        self.assertFalse(writer.lost_qualifier(dict(a,headline="Hay cerca de 10.000 demoras")))

    def test_repetition(self):
        article = dict(headline="700 cancelaciones y 10.000 retrasos de vuelos", deck="El viernes hubo tormentas.", body="Hubo 10.000 retrasos de vuelos y 700 cancelaciones.")
        self.assertTrue(writer.repeated_lead(article))
        self.assertFalse(writer.repeated_lead(dict(article, body="En la costa se cerraron carreteras.")))

    def test_repair_before_verification(self):
        art = dict(headline="700 cancelaciones y 10.000 retrasos", deck="Tormentas en el país.", body="700 cancelaciones y 10.000 retrasos.\n\n"+"Información "*120)
        corrected=dict(headline="Las tormentas dejan 700 vuelos cancelados",deck="Hubo carreteras cortadas.",opening="Se registraron 10.000 retrasos.")
        with patch.object(writer,"draft_pass",return_value=art), patch.object(writer,"edit_pass",return_value=art), patch.object(writer,"chat",return_value=json.dumps(corrected)), patch.object(writer,"factcheck_pass",return_value=[]) as verify:
            result=writer.write_article([dict(name="Uno",url="https://uno.example")],cfg=dict(factcheck=True,provider="mock",model="test"),log=lambda x:None)
            self.assertEqual(verify.call_args.args[2]["headline"],corrected["headline"])
            self.assertIn("Información "*110,result["body"])

    def test_mismatch(self):
        art=dict(headline=TITLE,deck="Contexto",body="Palabra "*120)
        sources=[dict(name="Uno",url="https://uno.example"),dict(name="Dos",url="https://dos.example")]
        with patch.object(writer,"draft_pass",side_effect=[dict(art,source_mismatch=True),art]), patch.object(writer,"edit_pass",return_value=art), patch.object(writer,"factcheck_pass",return_value=[]):
            result=writer.write_article(sources,cfg=dict(factcheck=True,provider="mock",model="test"),log=lambda x:None)
            self.assertNotIn("dos.example",result["html"])
            self.assertIn("uno.example",result["html"])
