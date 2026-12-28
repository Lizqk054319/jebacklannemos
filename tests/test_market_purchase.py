import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
from market_purchase import detect_purchase_dialog


class PurchaseDialogTests(unittest.TestCase):
    @patch("market_purchase._label_bounds")
    def test_requires_green_confirm_left_and_red_back_right(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(220,380,340,405)),
            ("wroc",(490,380,570,405)),
        ]
        result=detect_purchase_dialog(image)
        self.assertIsNotNone(result)
        self.assertLess(result.confirm.center[0],result.back.center[0])
        self.assertEqual(result.confirm.color,"green")
        self.assertEqual(result.back.color,"red")

    @patch("market_purchase._label_bounds")
    def test_rejects_reversed_button_order(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((500,300,560,360),fill="#39d353")
        draw.rectangle((250,300,310,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(470,380,590,405)),
            ("wroc",(220,380,340,405)),
        ]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_rejects_missing_back_label(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[("potwierdz zakup",(220,380,340,405))]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_rejects_labels_far_from_their_color_controls(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(40,30,160,55)),
            ("wroc",(650,30,710,55)),
        ]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_rejects_ambiguous_multiple_green_controls(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((180,300,240,360),fill="#39d353")
        draw.rectangle((350,300,410,360),fill="#39d353")
        draw.rectangle((560,300,620,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(150,380,270,405)),
            ("wroc",(550,380,630,405)),
        ]
        self.assertIsNone(detect_purchase_dialog(image))


if __name__=="__main__":
    unittest.main()
