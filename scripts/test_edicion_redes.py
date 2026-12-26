import unittest,json
from unittest.mock import patch
import daily_edition as d, writer, social_copy as sc

class DeskTests(unittest.TestCase):
    def test_timetable(self):
        raw=b'<p>Servicio de transporte para este viernes de Navidad de 9:00 a. m. a 9:00 p. m.</p><ul><li>31 diciembre 5:30 a. m. a 9:00 p. m.</li></ul>'
        with patch.object(d,'http_get',return_value=raw):
            text=d.extract_article('https://example.org')
        self.assertIn('5:30 a. m.',text)
        self.assertIn('9:00 p. m.',text)
        self.assertTrue(writer.clock_errors(text,'5:30 p. m.'))
        self.assertFalse(writer.clock_errors(text,'5:30 a. m.'))
        self.assertTrue(writer.clock_errors(text,'Se repetirá el 31 de diciembre y el 1 de enero'))
    def test_contradiction(self):
        with patch.object(writer,'chat',return_value='{"ok":false,"unsupported":[]}'):
            with self.assertRaises(writer.WriterError): writer.factcheck_pass({},[],{})
    def test_social(self):
        p=dict(title="Una tienda de Quito",plaintext="Cuesta 340 pesos en una tienda.",url="",id="x")
        self.assertFalse(sc.clean('Costaba 350 pesos',sc.material(p),100))
        self.assertTrue(sc.clean('Costaba 340 pesos',sc.material(p),100))
        row=dict.fromkeys(sc.LIMITS,'En una tienda de Quito cuesta 340 pesos.')
        self.assertTrue(sc.review_row(p,row)[1])
        with patch.object(writer,'chat',return_value=json.dumps(row)) as c:
            self.assertIsNone(sc.render(p,{}))
            self.assertEqual(c.call_count,3)
    def test_local_scope(self):
        p=dict(title="Un comercio de Lima",plaintext="Una tienda local cobra 30 pesos")
        _,issues=sc.review_row(p,dict(texto="En Lima se pagan 30 pesos por el producto"))
        self.assertTrue(any("tienda concreta" in x for x in issues))

    def test_law(self):
        p=dict(title="Una jueza ordena recuperar el servicio")
        _,issues=sc.review_row(p,dict(texto="El sistema ya funciona para todos"))
        self.assertTrue(any("obligación" in x for x in issues))
    def test_schedule_distinct(self):
        x="Metro de Caracas y ferrocarril del Tuy cierran a las 9:00 p. m."
        wa="Metro de Caracas y ferrocarril del Tuy\n25 de diciembre de 9:00 a. m. a 9:00 p. m.\n31 de diciembre de 5:30 a. m. a 9:00 p. m."
        _,issues=sc.review_row(dict(title=x,plaintext=wa),dict(texto=x,whatsapp=wa))
        self.assertFalse(any("whatsapp" in v for v in issues))
    def test_retry(self):
        p=dict(title='Cultura en Lima',id='a',url='')
        row=dict(zip(sc.LIMITS,['Abren las puertas de la biblioteca','Puedes visitar la muestra en familia','¿Qué libros hay en el centro?','Un rincón para leer en compañía','Busca las novedades en el parque','Historia de los autores del festival','Lima abre el programa cultural']))
        bad=dict(row,video=row['texto'])
        with patch.object(writer,'chat',side_effect=list(map(json.dumps,[bad,dict(video=row['video']),dict(ok=True,errores=[])]))):
            self.assertEqual(sc.render(p,{})['video'],row['video'])
    def test_cover(self):
        article=dict(headline="Sin cambios",deck="Información",body="Servicio de 5:30 a. m. a 9:00 p. m.")
        with patch.object(writer,"chat",return_value=json.dumps(dict(headline="El tren parte a las 5:30 p. m.",deck="El servicio saldrá desde la estación."))):
            self.assertEqual(writer.cover_pass({},article),article)
