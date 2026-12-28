import unittest
from PIL import Image,ImageDraw
from market_navigation import detect_navigation_buttons, detect_market_navigation
class NavigationDetectionTests(unittest.TestCase):
 def test_market_confirmation_is_required(self):
  im=Image.new("RGB",(640,420),"#15131a"); d=ImageDraw.Draw(im); d.rectangle((430,340,470,380),fill="#e53935"); d.rectangle((530,340,570,380),fill="#39d353")
  self.assertIsNone(detect_market_navigation(im,market_confirmed=False))
  self.assertIsNotNone(detect_market_navigation(im,market_confirmed=True))

 def test_pair(self):
  im=Image.new("RGB",(640,420),"#15131a"); d=ImageDraw.Draw(im); d.rectangle((430,340,470,380),fill="#e53935"); d.rectangle((530,340,570,380),fill="#39d353")
  p=detect_navigation_buttons(im); self.assertIsNotNone(p); self.assertLess(p.previous[0],p.next[0]); self.assertEqual(p.previous[1],p.next[1])
 def test_ambiguous(self):
  im=Image.new("RGB",(640,420),"#15131a"); d=ImageDraw.Draw(im); d.rectangle((330,340,370,380),fill="#e53935"); d.rectangle((430,340,470,380),fill="#39d353"); d.rectangle((530,340,570,380),fill="#39d353")
  self.assertIsNone(detect_navigation_buttons(im))
 def test_multiple_red_controls_are_rejected(self):
  im=Image.new("RGB",(640,420),"#15131a"); d=ImageDraw.Draw(im)
  d.rectangle((330,340,370,380),fill="#e53935"); d.rectangle((430,340,470,380),fill="#e53935"); d.rectangle((530,340,570,380),fill="#39d353")
  self.assertIsNone(detect_navigation_buttons(im))
 def test_misaligned(self):
  im=Image.new("RGB",(640,420),"#15131a"); d=ImageDraw.Draw(im); d.rectangle((430,300,470,340),fill="#e53935"); d.rectangle((530,350,570,390),fill="#39d353")
  self.assertIsNone(detect_navigation_buttons(im))
if __name__=="__main__": unittest.main()
