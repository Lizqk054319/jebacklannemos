import unittest
from unittest.mock import patch
from PIL import Image, ImageDraw
from market_purchase import detect_purchase_dialog, purchase_dialogs_stable


class PurchaseDialogTests(unittest.TestCase):
    @patch("market_purchase._label_bounds")
    def test_requires_green_confirm_left_and_red_back_right(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(220,380,340,405),0.98),
            ("wroc",(490,380,570,405),0.97),
        ]
        result=detect_purchase_dialog(image)
        self.assertIsNotNone(result)
        self.assertLess(result.confirm.center[0],result.back.center[0])
        self.assertEqual(result.confirm.color,"green")
        self.assertEqual(result.back.color,"red")


    @patch("market_purchase._label_bounds")
    def test_rejects_low_real_ocr_confidence(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(220,380,340,405),0.84),
            ("wroc",(490,380,570,405),0.99),
        ]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_legacy_label_records_without_confidence_fail_closed(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(220,380,340,405)),
            ("wroc",(490,380,570,405)),
        ]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_rejects_reversed_button_order(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((500,300,560,360),fill="#39d353")
        draw.rectangle((250,300,310,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(470,380,590,405),0.98),
            ("wroc",(220,380,340,405),0.98),
        ]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_rejects_missing_back_label(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[("potwierdz zakup",(220,380,340,405),0.98)]
        self.assertIsNone(detect_purchase_dialog(image))

    @patch("market_purchase._label_bounds")
    def test_rejects_labels_far_from_their_color_controls(self, labels):
        image=Image.new("RGB",(800,500),"#17121f")
        draw=ImageDraw.Draw(image)
        draw.rectangle((250,300,310,360),fill="#39d353")
        draw.rectangle((500,300,560,360),fill="#e53935")
        labels.return_value=[
            ("potwierdz zakup",(40,30,160,55),0.98),
            ("wroc",(650,30,710,55),0.98),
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
            ("potwierdz zakup",(150,380,270,405),0.98),
            ("wroc",(550,380,630,405),0.98),
        ]
        self.assertIsNone(detect_purchase_dialog(image))


class StablePurchaseDialogTests(unittest.TestCase):
    def setUp(self):
        from market_purchase import PurchaseControl, PurchaseDialog
        self.dialog_type = PurchaseDialog
        self.control_type = PurchaseControl
        self.first = PurchaseDialog(
            PurchaseControl((280, 330), (250, 300, 310, 360), "green"),
            PurchaseControl((530, 330), (500, 300, 560, 360), "red"),
            0.95, "Potwierdź zakup", "Wróć",
        )

    def shifted(self, dx=2, dy=1, bounds_delta=2, confidence=0.93):
        from market_purchase import PurchaseControl, PurchaseDialog
        def move(control):
            x0,y0,x1,y1=control.bounds
            return PurchaseControl(
                (control.center[0]+dx, control.center[1]+dy),
                (x0+bounds_delta,y0+bounds_delta,x1+bounds_delta,y1+bounds_delta),
                control.color,
            )
        return PurchaseDialog(move(self.first.confirm), move(self.first.back),
                              confidence, self.first.confirm_label, self.first.back_label)

    def test_accepts_two_stable_consecutive_detections(self):
        result = purchase_dialogs_stable(self.first, self.shifted())
        self.assertIsNotNone(result)
        self.assertEqual(result.confirm.color, "green")
        self.assertEqual(result.back.color, "red")

    def test_rejects_missing_second_detection(self):
        self.assertIsNone(purchase_dialogs_stable(self.first, None))

    def test_rejects_large_position_change(self):
        self.assertIsNone(purchase_dialogs_stable(self.first, self.shifted(dx=30)))

    def test_rejects_large_bounds_change(self):
        self.assertIsNone(purchase_dialogs_stable(self.first, self.shifted(bounds_delta=30)))

    def test_rejects_low_confidence(self):
        self.assertIsNone(purchase_dialogs_stable(self.first, self.shifted(confidence=0.7)))

    def test_rejects_different_labels(self):
        from market_purchase import PurchaseDialog
        other = PurchaseDialog(self.first.confirm, self.first.back, 0.95,
                               "Potwierdź zakup", "Anuluj")
        self.assertIsNone(purchase_dialogs_stable(self.first, other))


if __name__=="__main__":
    unittest.main()
