import sys
import io
from PyQt5 import QtCore, QtGui, QtWidgets
from PyQt5.QtWidgets import QApplication, QWidget, QLabel, QLineEdit, QPushButton, QVBoxLayout, QFileDialog, QMessageBox
import qrcode
from PIL.ImageQt import ImageQt


class QRGenerator(QWidget):
	def __init__(self):
		super().__init__()
		self.setWindowTitle('QR 코드 생성기')
		self.setFixedSize(420, 480)

		self.url_edit = QLineEdit(self)
		self.url_edit.setPlaceholderText('URL을 입력하세요 (예: https://example.com)')

		self.generate_btn = QPushButton('생성', self)
		self.generate_btn.clicked.connect(self.generate_qr)

		self.save_btn = QPushButton('이미지 저장', self)
		self.save_btn.setEnabled(False)
		self.save_btn.clicked.connect(self.save_image)

		self.image_label = QLabel(self)
		self.image_label.setAlignment(QtCore.Qt.AlignCenter)
		self.image_label.setFixedSize(380, 380)
		self.image_label.setStyleSheet('background: #ffffff; border: 1px solid #cccccc;')

		layout = QVBoxLayout()
		layout.addWidget(self.url_edit)
		layout.addWidget(self.generate_btn)
		layout.addWidget(self.image_label)
		layout.addWidget(self.save_btn)

		self.setLayout(layout)

		self.qr_image = None

	def generate_qr(self):
		url = self.url_edit.text().strip()
		if not url:
			QMessageBox.warning(self, '입력 오류', 'URL을 입력해주세요.')
			return

		try:
			qr = qrcode.QRCode(version=1, error_correction=qrcode.constants.ERROR_CORRECT_H, box_size=10, border=4)
			qr.add_data(url)
			qr.make(fit=True)
			img = qr.make_image(fill_color='black', back_color='white').convert('RGB')

			self.qr_image = img

			qim = ImageQt(img)
			pix = QtGui.QPixmap.fromImage(qim)
			pix = pix.scaled(self.image_label.width(), self.image_label.height(), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
			self.image_label.setPixmap(pix)
			self.save_btn.setEnabled(True)
		except Exception as e:
			QMessageBox.critical(self, '생성 실패', f'QR 생성 중 오류가 발생했습니다:\n{e}')

	def save_image(self):
		if self.qr_image is None:
			QMessageBox.warning(self, '저장 오류', '먼저 QR 코드를 생성하세요.')
			return

		options = QFileDialog.Options()
		options |= QFileDialog.DontUseNativeDialog
		path, _ = QFileDialog.getSaveFileName(self, '이미지 저장', 'qrcode.png', 'PNG Files (*.png);;All Files (*)', options=options)
		if path:
			try:
				# Ensure proper extension
				if not (path.lower().endswith('.png')):
					path += '.png'
				self.qr_image.save(path, format='PNG')
				QMessageBox.information(self, '저장 완료', f'이미지를 저장했습니다:\n{path}')
			except Exception as e:
				QMessageBox.critical(self, '저장 실패', f'이미지 저장 중 오류가 발생했습니다:\n{e}')


def main():
	app = QApplication(sys.argv)
	win = QRGenerator()
	win.show()
	sys.exit(app.exec_())


if __name__ == '__main__':
	main()

