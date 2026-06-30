#!/usr/bin/env python3
# -*- coding: utf-8 -*-

#
# SPDX-License-Identifier: GPL-3.0
#
# GNU Radio Python Flow Graph
# Title: Not titled yet
# Author: intemnetslab
# GNU Radio version: 3.10.7.0

from packaging.version import Version as StrictVersion
from PyQt5 import Qt
from gnuradio import qtgui
from gnuradio import blocks, gr
from gnuradio import gr
from gnuradio.filter import firdes
from gnuradio.fft import window
import sys
import signal
from PyQt5 import Qt
from argparse import ArgumentParser
from gnuradio.eng_arg import eng_float, intx
from gnuradio import eng_notation
from gnuradio import uhd
import time
import satellites.components.deframers
import satellites.components.demodulators
import sip

from datetime import datetime
import pmt
import os



class PDUCaptureSink(gr.sync_block):

    def __init__(self):
        gr.sync_block.__init__(self, name="PDU Capture Sink", in_sig=[], out_sig=[])
        self.message_port_register_in(pmt.intern("in"))
        self.set_msg_handler(pmt.intern("in"), self.handle_msg)
        self.last_pdu_bytes = None
        self.packet_chunks = []
        
    def handle_msg(self, msg):
    	if pmt.is_pdu(msg):
    	    data = pmt.cdr(msg)
    	    if pmt.is_u8vector(data):
    	    	self.last_pdu_bytes = bytes(pmt.u8vector_elements(data))
    	    	chunks = [self.last_pdu_bytes[i:i+16] for i in range(0, len(self.last_pdu_bytes), 16)]
    	    	self.packet_chunks.append(chunks)
    	    	self.print_without_offsets(chunks)
    
    def print_without_offsets(self, chunks):
    	total_bytes = sum(len(c) for c in chunks)
    	sys.stderr.write(f"[PDUCapture] PDU length = {total_bytes} bytes\n")
    	for chunk in chunks:
            hex_str = ' '.join(f"{b:02x}" for b in chunk)
            sys.stderr.write(f"{hex_str}\n")
    	sys.stderr.write("\n")
    	sys.stderr.flush()

    def clear_packets(self):
    	self.packet_chunks.clear()
    	sys.stderr.write("[PDUCapture] Packet storage cleared.\n")
    	# Use by putting the following line in class sat_Downlink:
    	# self.pdu_capture.clear_packets()
    
    # Save stored packets as hex .txt file.
    
    # include_headers=True -> add 'Packet X (Y bytes)' lines and blank lines after each packet.
    # include_address=True -> keep full PDU (including AX.25 header for each packet).
    # include_address=False -> strip first 16 bytes (AX.25 header) from each packet.
    
    # INCLUDE_ADDRESS IS NOT FUNCTIONAL AS OF MAY 28, 2026.
    
    def save_hex_text(self, filename="packets_hex.txt", include_headers=True, include_address=True, header_bytes=16):
    	with open(filename, "w") as f:
            for pkt_idx, chunks in enumerate(self.packet_chunks):
                full_pdu = b''.join(chunks)
                if include_address:
                    pdu_to_save = full_pdu
                else:
                    pdu_to_save = full_pdu[header_bytes:] if len(full_pdu) > header_bytes else b''
                save_chunks = [pdu_to_save[i:i+header_bytes] for i in range(0, len(pdu_to_save), header_bytes)]
                if include_headers:
                    f.write(f"Packet {pkt_idx} ({len(pdu_to_save)} bytes)\n")
                for chunk in chunks:
                    hex_str = ' '.join(f"{b:02x}" for b in chunk)
                    f.write(f"{hex_str}\n")
                if include_headers:
                    f.write("\n")
    	sys.stderr.write(f"[PDUCapture] Saved hex dump to {filename}\n")
    	sys.stderr.flush()


class sat_Downlink(gr.top_block, Qt.QWidget):

    def __init__(self):
        gr.top_block.__init__(self, "Not titled yet", catch_exceptions=True)
        Qt.QWidget.__init__(self)
        self.setWindowTitle("Not titled yet")
        qtgui.util.check_set_qss()
        try:
            self.setWindowIcon(Qt.QIcon.fromTheme('gnuradio-grc'))
        except BaseException as exc:
            print(f"Qt GUI: Could not set Icon: {str(exc)}", file=sys.stderr)
        self.top_scroll_layout = Qt.QVBoxLayout()
        self.setLayout(self.top_scroll_layout)
        self.top_scroll = Qt.QScrollArea()
        self.top_scroll.setFrameStyle(Qt.QFrame.NoFrame)
        self.top_scroll_layout.addWidget(self.top_scroll)
        self.top_scroll.setWidgetResizable(True)
        self.top_widget = Qt.QWidget()
        self.top_scroll.setWidget(self.top_widget)
        self.top_layout = Qt.QVBoxLayout(self.top_widget)
        self.top_grid_layout = Qt.QGridLayout()
        self.top_layout.addLayout(self.top_grid_layout)

        self.settings = Qt.QSettings("GNU Radio", "sat_Downlink")

        try:
            if StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
                self.restoreGeometry(self.settings.value("geometry").toByteArray())
            else:
                self.restoreGeometry(self.settings.value("geometry"))
        except BaseException as exc:
            print(f"Qt GUI: Could not restore geometry: {str(exc)}", file=sys.stderr)

        ##################################################
        # Variables
        ##################################################
        self.samp_rate = samp_rate = 1000000
        self.center_freq = center_freq = 435000000

        ##################################################
        # Blocks
        ##################################################

        self.uhd_usrp_source_0 = uhd.usrp_source(
            ",".join(("", '')),
            uhd.stream_args(
                cpu_format="fc32",
                args='',
                channels=list(range(0,1)),
            ),
        )
        self.uhd_usrp_source_0.set_samp_rate(samp_rate)
        # No synchronization enforced.

        self.uhd_usrp_source_0.set_center_freq(center_freq, 0)
        self.uhd_usrp_source_0.set_antenna("RX2", 0)
        self.uhd_usrp_source_0.set_bandwidth(20000, 0)
        self.uhd_usrp_source_0.set_gain(15, 0)
        self.satellites_fsk_demodulator_0 = satellites.components.demodulators.fsk_demodulator(baudrate = 9600, samp_rate = samp_rate, iq = True, subaudio = True, options="")
        self.satellites_ax25_deframer_0 = satellites.components.deframers.ax25_deframer(g3ruh_scrambler=True, options="")
        self.qtgui_sink_x_0 = qtgui.sink_c(
            1024, #fftsize
            window.WIN_BLACKMAN_hARRIS, #wintype
            0, #fc
            samp_rate, #bw
            "", #name
            True, #plotfreq
            True, #plotwaterfall
            True, #plottime
            True, #plotconst
            None # parent
        )
        self.qtgui_sink_x_0.set_update_time(1.0/10)
        self._qtgui_sink_x_0_win = sip.wrapinstance(self.qtgui_sink_x_0.qwidget(), Qt.QWidget)

        self.qtgui_sink_x_0.enable_rf_freq(False)

        self.top_layout.addWidget(self._qtgui_sink_x_0_win)
        self.blocks_message_debug_1 = blocks.message_debug(True, gr.log_levels.info)

        self.pdu_capture = PDUCaptureSink()

        ##################################################
        # Connections
        ##################################################
        self.msg_connect((self.satellites_ax25_deframer_0, 'out'), (self.blocks_message_debug_1, 'print'))
        self.msg_connect((self.satellites_ax25_deframer_0, 'out'), (self.pdu_capture, 'in'))
        self.connect((self.satellites_fsk_demodulator_0, 0), (self.satellites_ax25_deframer_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.qtgui_sink_x_0, 0))
        self.connect((self.uhd_usrp_source_0, 0), (self.satellites_fsk_demodulator_0, 0))
        
        self.check_timer = Qt.QTimer()
        self.check_timer.timeout.connect(self.check_packet_count)
        self.check_timer.start(1000) # Checks for 5 packets every 1 second.
        
    def check_packet_count(self):
        if hasattr(self, 'pdu_capture') and self.pdu_capture:
            num_packets = len(self.pdu_capture.packet_chunks)
            
            # Change the number of packets as needed.
            if num_packets >= 5:
            	timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            	os.makedirs("packets", exist_ok=True)
            	filename = os.path.join("packets", f"{timestamp}_0{num_packets}_packets.txt")
            	
            	# include_headers=True to keep headers.
            	# include_address=False to strip address.
            	self.pdu_capture.save_hex_text(filename, False, True)
            	self.pdu_capture.clear_packets()
            	sys.stderr.write(f"Saved and cleared after {num_packets} packets.\n\n")
            	sys.stderr.flush()

    def closeEvent(self, event):
        self.settings = Qt.QSettings("GNU Radio", "sat_Downlink")
        self.settings.setValue("geometry", self.saveGeometry())
        self.stop()
        self.wait()

        event.accept()

    def get_samp_rate(self):
        return self.samp_rate

    def set_samp_rate(self, samp_rate):
        self.samp_rate = samp_rate
        self.qtgui_sink_x_0.set_frequency_range(0, self.samp_rate)
        self.uhd_usrp_source_0.set_samp_rate(self.samp_rate)

    def get_center_freq(self):
        return self.center_freq

    def set_center_freq(self, center_freq):
        self.center_freq = center_freq
        self.uhd_usrp_source_0.set_center_freq(self.center_freq, 0)




def main(top_block_cls=sat_Downlink, options=None):

    if StrictVersion("4.5.0") <= StrictVersion(Qt.qVersion()) < StrictVersion("5.0.0"):
        style = gr.prefs().get_string('qtgui', 'style', 'raster')
        Qt.QApplication.setGraphicsSystem(style)
    qapp = Qt.QApplication(sys.argv)

    tb = top_block_cls()

    tb.start()

    tb.show()

    def sig_handler(sig=None, frame=None):
        tb.stop()
        tb.wait()

        Qt.QApplication.quit()

    signal.signal(signal.SIGINT, sig_handler)
    signal.signal(signal.SIGTERM, sig_handler)

    timer = Qt.QTimer()
    timer.start(500)
    timer.timeout.connect(lambda: None)

    qapp.exec_()

if __name__ == '__main__':
    main()
