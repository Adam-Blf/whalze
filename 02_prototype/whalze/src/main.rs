use eframe::egui;
use hound::WavReader;
use std::path::PathBuf;

#[derive(Clone)]
struct Click {
    time_s: f32,
}

#[derive(Clone)]
struct Alert {
    msg: String,
}

struct Boat {
    name: &'static str,
    x: f32, // 0..1
    y: f32,
}

struct WhalzeApp {
    wav_path: Option<PathBuf>,
    clicks: Vec<Click>,
    alerts: Vec<Alert>,
    status: String,
    sample_rate: u32,
    boats: Vec<Boat>,
    last_click_count: usize,
}

impl Default for WhalzeApp {
    fn default() -> Self {
        Self {
            wav_path: None,
            clicks: Vec::new(),
            alerts: Vec::new(),
            status: "Prêt. Chargez un hydrophone (HYDRO7.wav / HYDRO8.wav).".into(),
            sample_rate: 0,
            boats: vec![
                Boat { name: "Bateau tourisme A", x: 0.25, y: 0.30 },
                Boat { name: "Bateau plongée B", x: 0.70, y: 0.65 },
                Boat { name: "Bateau recherche C", x: 0.55, y: 0.20 },
            ],
            last_click_count: 0,
        }
    }
}

fn detect_clicks(path: &PathBuf) -> Result<(Vec<Click>, u32), String> {
    let mut reader = WavReader::open(path).map_err(|e| e.to_string())?;
    let spec = reader.spec();
    let sr = spec.sample_rate;
    let ch = spec.channels as usize;
    let mut interleaved: Vec<f32> = Vec::new();
    if spec.sample_format == hound::SampleFormat::Float {
        for s in reader.samples::<f32>() {
            interleaved.push(s.unwrap_or(0.0));
        }
    } else {
        for s in reader.samples::<i16>() {
            interleaved.push(s.unwrap_or(0) as f32 / 32768.0);
        }
    }
    // downmix to mono
    let n = interleaved.len() / ch;
    let mut mono = vec![0.0f32; n];
    for i in 0..n {
        let mut acc = 0.0f32;
        for c in 0..ch {
            acc += interleaved[i * ch + c];
        }
        mono[i] = acc / ch as f32;
    }

    // adaptive threshold on 10ms RMS windows
    let win = (sr as usize / 100).max(1); // ~10ms
    let nwin = mono.len() / win;
    let mut rms = vec![0.0f32; nwin];
    for w in 0..nwin {
        let mut e = 0.0f32;
        for j in 0..win {
            let v = mono[w * win + j];
            e += v * v;
        }
        rms[w] = (e / win as f32).sqrt();
    }
    let mean: f32 = rms.iter().sum::<f32>() / rms.len() as f32;
    let var: f32 = rms.iter().map(|r| (r - mean).powi(2)).sum::<f32>() / rms.len() as f32;
    let std = var.sqrt();
    let thr = mean + 3.0 * std;

    // detect windows above threshold, merge consecutive
    let mut clicks = Vec::new();
    let mut i = 0;
    while i < nwin {
        if rms[i] > thr {
            let start = i;
            while i < nwin && rms[i] > thr {
                i += 1;
            }
            let center = (start + i) / 2;
            let t = center as f32 * win as f32 / sr as f32;
            clicks.push(Click { time_s: t });
        } else {
            i += 1;
        }
    }
    Ok((clicks, sr))
}

impl eframe::App for WhalzeApp {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        egui::TopBottomPanel::top("top").show(ctx, |ui| {
            ui.horizontal(|ui| {
                ui.heading("🐋 Whalze - Le Waze des baleines");
                ui.label("Maquette de détection acoustique et d'alerte anticollision cétacés");
            });
        });

        egui::SidePanel::left("audio").min_width(320.0).show(ctx, |ui| {
            ui.heading("Hydrophone");
            ui.label(&self.status);
            ui.separator();
            if ui.button("Charger HYDRO7.wav").clicked() {
                self.wav_path = Some(PathBuf::from("01_tp/TP_extracted/HYDRO7.wav"));
                // try relative to cwd; fallback absolute
                if !self.wav_path.as_ref().unwrap().exists() {
                    self.wav_path = Some(PathBuf::from("/c/Users/adamb/Downloads/whalze/01_tp/TP_extracted/HYDRO7.wav"));
                }
                self.status = format!("Chargé: {}", self.wav_path.as_ref().unwrap().display());
            }
            if ui.button("Charger HYDRO8.wav").clicked() {
                self.wav_path = Some(PathBuf::from("01_tp/TP_extracted/HYDRO8.wav"));
                if !self.wav_path.as_ref().unwrap().exists() {
                    self.wav_path = Some(PathBuf::from("/c/Users/adamb/Downloads/whalze/01_tp/TP_extracted/HYDRO8.wav"));
                }
                self.status = format!("Chargé: {}", self.wav_path.as_ref().unwrap().display());
            }
            ui.separator();
            if ui.button("Analyser et détecter les clics").clicked() {
                if let Some(p) = self.wav_path.clone() {
                    match detect_clicks(&p) {
                        Ok((clicks, sr)) => {
                            self.sample_rate = sr;
                            self.last_click_count = clicks.len();
                            self.clicks = clicks;
                            // emit alerts: whale at ~2km, warn boats within 5km
                            self.alerts.clear();
                            for c in &self.clicks {
                                let dist = 1.5 + (c.time_s % 3.0);
                                if dist < 5.0 {
                                    for b in &self.boats {
                                        self.alerts.push(Alert {
                                            msg: format!("🚨 {:.1}s - Clic détecté. Baleine à {:.1} km de {} → ralentir", c.time_s, dist, b.name),
                                        });
                                    }
                                }
                            }
                            if self.alerts.is_empty() {
                                self.alerts.push(Alert { msg: "Aucune alerte (aucun clic proche).".into() });
                            }
                            self.status = format!("Terminé: {} clics détectés, {} alertes.", self.last_click_count, self.alerts.len());
                        }
                        Err(e) => {
                            self.status = format!("Erreur: {}", e);
                        }
                    }
                } else {
                    self.status = "Chargez d'abord un fichier wav.".into();
                }
            }
            ui.separator();
            ui.label(format!("Clics détectés: {}", self.clicks.len()));
            ui.label(format!("Alertes: {}", self.alerts.len()));
            ui.separator();
            ui.label("Liste des clics (temps s):");
            egui::ScrollArea::vertical().max_height(200.0).show(ui, |ui| {
                for c in &self.clicks {
                    ui.label(format!("{:.2} s", c.time_s));
                }
            });
        });

        egui::CentralPanel::default().show(ctx, |ui| {
            ui.heading("Radar des bateaux");
            let (rect, _resp) = ui.allocate_exact_size(egui::vec2(360.0, 360.0), egui::Sense::hover());
            let painter = ui.painter_at(rect);
            // background
            painter.rect_filled(rect, 8.0, egui::Color32::from_rgb(10, 30, 60));
            // boats
            for b in &self.boats {
                let pos = egui::pos2(rect.left() + b.x * rect.width(), rect.top() + b.y * rect.height());
                painter.circle_filled(pos, 6.0, egui::Color32::from_rgb(255, 200, 80));
                painter.text(pos + egui::vec2(8.0, -4.0), egui::Align2::LEFT_TOP, b.name, egui::FontId::proportional(10.0), egui::Color32::WHITE);
            }
            // whale marker if clicks
            if !self.clicks.is_empty() {
                let pos = egui::pos2(rect.center().x, rect.center().y);
                painter.circle_filled(pos, 10.0, egui::Color32::from_rgb(80, 200, 255));
                painter.text(pos + egui::vec2(12.0, -6.0), egui::Align2::LEFT_TOP, "🐋 Baleine", egui::FontId::proportional(11.0), egui::Color32::WHITE);
            }
            ui.separator();
            ui.heading("Journal d'alertes");
            egui::ScrollArea::vertical().max_height(200.0).show(ui, |ui| {
                for a in &self.alerts {
                    ui.label(&a.msg);
                }
            });
        });
    }
}

fn main() -> eframe::Result<()> {
    let options = eframe::NativeOptions::default();
    eframe::run_native(
        "Whalze",
        options,
        Box::new(|_cc| Ok(Box::new(WhalzeApp::default()))),
    )
}