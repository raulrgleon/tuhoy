from editor import *
import redes_secciones as social_copy
def redes(a,section,cfg,feedback=''):
 post=dict(title=a['headline'],custom_excerpt=a['deck'],plaintext=a['body'],seccion=section,idea=a['social']+' '+feedback)
 return social_copy.render(post,cfg)
