# app.py - Kombineret tog- og cykelsystem med station board
from flask import Flask, jsonify, request
import random
import time

app = Flask(__name__)

# ===== SYSTEM CLASS =====
class TrainBikeSystem:
    def __init__(self):
        # Carriage configuration
        self.carriage_config = {1: 7, 2: 0, 3: 0, 4: 8, 5: 8, 6: 0, 7: 0, 8: 7}
        
        # Initialize bike slots
        self.bike_slots = {}
        for carriage, total in self.carriage_config.items():
            self.bike_slots[carriage] = [False] * total if total > 0 else []
        
        self.update_available_bikes()
        self.simulate_other_carriages()
        
        # Multiple trains
        self.current_train_index = 0
        self.trains = [
            {"destination": "Køge", "time": "10:30", "track": "1", "status": "On time", "via": "via Østerport", "stops": "Valby · Carlsberg · Dybbølsbro · Hovedbanegården · Vesterport · Nørreport · Østerport · Nordhavn · Hellerup · Klampenborg"},
            {"destination": "Hillerød", "time": "10:45", "track": "2", "status": "On time", "via": "via Lyngby", "stops": "Nørreport · Østerport · Hellerup · Lyngby · Holte · Birkerød · Allerød"},
            {"destination": "Hundige", "time": "12:00", "track": "1", "status": "On time", "via": "via København", "stops": "Vesterport · Hovedbanegården · Dybbølsbro · Carlsberg · Valby · Brøndby"},
            {"destination": "Holte", "time": "12:15", "track": "2", "status": "On time", "via": "via Hørsholm", "stops": "Nørreport · Østerport · Hellerup · Gentofte · Jægersborg"}
        ]
        
        self.log_messages = ["=== Lyngby Station - Tog Information ===", "System klar"]
        self.add_log("Cykelvogne: 1, 4, 5, 8")

    def update_available_bikes(self):
        self.available_bikes = {}
        self.total_bikes = {}
        for carriage, slots in self.bike_slots.items():
            self.available_bikes[carriage] = sum(1 for s in slots if not s) if slots else 0
            self.total_bikes[carriage] = len(slots)

    def simulate_other_carriages(self):
        for carriage in [4, 5, 8]:
            if carriage in self.bike_slots and self.bike_slots[carriage]:
                total = len(self.bike_slots[carriage])
                occupied = random.randint(int(total * 0.3), int(total * 0.7))
                slots = [False] * total
                for pos in random.sample(range(total), occupied):
                    slots[pos] = True
                self.bike_slots[carriage] = slots
        self.update_available_bikes()

    def add_log(self, message):
        timestamp = time.strftime("%H:%M:%S")
        self.log_messages.append(f"[{timestamp}] {message}")
        if len(self.log_messages) > 50:
            self.log_messages.pop(0)

    def park_bike(self, carriage, slot):
        if carriage != 1:
            return {"success": False, "message": "Kun vogn 1 kan styres"}
        if carriage not in self.bike_slots or slot >= len(self.bike_slots[carriage]):
            return {"success": False, "message": f"Ugyldigt slot (1-{len(self.bike_slots[carriage])})"}
        if self.bike_slots[carriage][slot]:
            return {"success": False, "message": f"Plads {slot+1} er optaget!"}
        
        self.bike_slots[carriage][slot] = True
        self.update_available_bikes()
        msg = f"✓ Cykel parkeret i vogn {carriage}, plads {slot+1}"
        self.add_log(msg)
        return {"success": True, "message": msg}

    def take_bike(self, carriage, slot):
        if carriage != 1:
            return {"success": False, "message": "Kun vogn 1 kan styres"}
        if carriage not in self.bike_slots or slot >= len(self.bike_slots[carriage]):
            return {"success": False, "message": f"Ugyldigt slot (1-{len(self.bike_slots[carriage])})"}
        if not self.bike_slots[carriage][slot]:
            return {"success": False, "message": f"Ingen cykel på plads {slot+1}!"}
        
        self.bike_slots[carriage][slot] = False
        self.update_available_bikes()
        msg = f"✓ Cykel taget fra vogn {carriage}, plads {slot+1}"
        self.add_log(msg)
        return {"success": True, "message": msg}

    def reset_carriage(self, carriage):
        if carriage not in self.bike_slots:
            return {"success": False, "message": "Vogn findes ikke"}
        
        if carriage == 1:
            self.bike_slots[carriage] = [False] * len(self.bike_slots[carriage])
        else:
            total = len(self.bike_slots[carriage])
            if total > 0:
                occupied = random.randint(int(total * 0.2), int(total * 0.5))
                slots = [False] * total
                for pos in random.sample(range(total), occupied):
                    slots[pos] = True
                self.bike_slots[carriage] = slots
        
        self.update_available_bikes()
        self.add_log(f"✓ Vogn {carriage} nulstillet")
        return {"success": True, "message": f"Vogn {carriage} nulstillet"}

    def set_carriage_bikes(self, carriage, total):
        if carriage not in self.carriage_config or total < 0:
            return {"success": False, "message": "Ugyldig konfiguration"}
        
        self.carriage_config[carriage] = total
        old_slots = self.bike_slots.get(carriage, [])
        new_slots = [False] * total
        for i in range(min(len(old_slots), total)):
            if old_slots[i]:
                new_slots[i] = True
        self.bike_slots[carriage] = new_slots
        self.update_available_bikes()
        self.add_log(f"✓ Vogn {carriage} opdateret til {total} cykler")
        return {"success": True, "message": f"Vogn {carriage} opdateret"}

    def get_status(self):
        status = {
            "carriages": {},
            "total_available": 0,
            "total_capacity": 0,
            "current_train": self.current_train_index,
            "trains": self.trains,
            "logs": self.log_messages[-10:],
            "carriage_config": self.carriage_config
        }
        
        for carriage, slots in self.bike_slots.items():
            if slots:
                occupied = sum(slots)
                available = len(slots) - occupied
                status["carriages"][carriage] = {
                    "total": len(slots),
                    "occupied": occupied,
                    "available": available,
                    "slots": [{"slot": i+1, "occupied": s} for i, s in enumerate(slots)],
                    "is_sensor": carriage == 1
                }
                status["total_available"] += available
                status["total_capacity"] += len(slots)
        
        return status

    def next_train(self):
        self.current_train_index = (self.current_train_index + 1) % len(self.trains)
        return self.current_train_index

# Create system instance
system = TrainBikeSystem()

# ===== HTML TEMPLATE =====
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="da">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lyngby Station</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Helvetica Neue', Arial, sans-serif; background: #f0f2f5; min-height: 100vh; padding: 20px; color: #1a202c; }
        .container { max-width: 1200px; margin: 0 auto; }

        /* Station Header */
        .station-header { background: #fff; border-bottom: 3px solid #ecc94b; border-radius: 8px 8px 0 0; padding: 15px 25px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .station-name { font-size: 2.2em; font-weight: 700; color: #2d3748; }
        .station-name small { font-size: 0.5em; color: #718096; font-weight: 300; }
        .station-time { font-size: 1.8em; font-weight: 300; color: #2b6cb0; font-family: 'Courier New', monospace; }
        .station-date { font-size: 0.9em; color: #718096; text-align: right; }

        /* Train Board */
        .train-board { background: #fff; border-bottom: 3px solid #ecc94b; padding: 20px 30px; text-align: center; margin-bottom: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .train-main { display: flex; justify-content: center; align-items: baseline; gap: 20px; flex-wrap: wrap; }
        .train-destination { font-size: 3.5em; font-weight: 700; color: #2d3748; }
        .train-via { font-size: 1.2em; color: #718096; margin: 0 10px; }
        .train-time { font-size: 2em; color: #2b6cb0; }
        .train-status { font-size: 1.5em; color: #38a169; }
        .train-track { font-size: 2em; color: #2d3748; margin: 5px 0; }
        .train-track span { color: #ecc94b; font-weight: 700; }
        .train-stops { font-size: 0.85em; color: #718096; margin: 5px 0; padding: 8px; background: #f7fafc; border-radius: 4px; }
        .train-stops strong { color: #2d3748; }
        .train-controls { margin-top: 10px; display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; }

        .btn { padding: 8px 20px; border: 1px solid #e2e8f0; border-radius: 4px; background: #fff; color: #4a5568; cursor: pointer; transition: all 0.3s; font-size: 0.9em; }
        .btn:hover { border-color: #ecc94b; color: #2d3748; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }

        /* Train Visualization */
        .train-visualization { background: #fff; border-bottom: 3px solid #ecc94b; padding: 20px; margin-bottom: 20px; overflow-x: auto; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .train-visual-label { color: #718096; font-size: 0.8em; text-transform: uppercase; letter-spacing: 2px; margin-bottom: 15px; text-align: center; }
        .trains-container { display: flex; gap: 30px; justify-content: center; flex-wrap: wrap; }
        .train-group { flex: 1; min-width: 350px; background: #f7fafc; border-radius: 8px; padding: 15px; border: 1px solid #e2e8f0; }
        .train-group-title { color: #2d3748; font-size: 1em; text-align: center; margin-bottom: 10px; font-weight: 600; letter-spacing: 1px; }
        .train-visual { display: flex; align-items: stretch; justify-content: center; gap: 3px; min-height: 120px; padding: 5px 0; }
        
        .train-carriage { background: #fff; border: 2px solid #e2e8f0; border-radius: 6px; padding: 6px 8px; min-width: 55px; flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; transition: all 0.3s; }
        .train-carriage:hover { transform: translateY(-3px); border-color: #ecc94b; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .train-carriage.sensor { border-color: #fc8181; background: #fff5f5; }
        .train-carriage .icon { font-size: 1.4em; }
        .train-carriage .number { font-size: 0.65em; font-weight: 700; color: #4a5568; }
        .train-carriage.sensor .number { color: #e53e3e; }
        .train-carriage .status { font-size: 0.55em; color: #718096; }
        .train-carriage .status .free { color: #38a169; }
        .train-carriage .status .occupied { color: #e53e3e; }
        
        .bike-dots { display: flex; gap: 2px; flex-wrap: wrap; justify-content: center; margin-top: 3px; }
        .bike-dot { width: 12px; height: 12px; border-radius: 50%; border: 2px solid #e2e8f0; cursor: default; display: flex; align-items: center; justify-content: center; font-size: 0.35em; color: #a0aec0; transition: all 0.2s; }
        .sensor .bike-dot { cursor: pointer; }
        .sensor .bike-dot:hover { transform: scale(1.3); z-index: 10; }
        .bike-dot.free { background: #c6f6d5; border-color: #48bb78; }
        .bike-dot.occupied { background: #fed7d7; border-color: #fc8181; }
        .no-bikes { font-size: 0.5em; color: #a0aec0; }

        /* Train 2 - Carriage List with Color Coding */
        .train-carriage-list { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; padding: 5px; }
        .carriage-item { background: #fff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 8px; text-align: center; transition: all 0.3s; }
        .carriage-item:hover { border-color: #ecc94b; transform: translateY(-2px); box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
        .carriage-item .carriage-label { font-size: 0.75em; color: #718096; font-weight: 600; }
        .carriage-item .carriage-icon-small { font-size: 1.2em; display: block; margin-bottom: 3px; }
        .carriage-item.sensor-item { border-color: #fc8181; background: #fff5f5; }
        .carriage-item.sensor-item .carriage-label { color: #e53e3e; }
        
        /* Color coding for availability */
        .carriage-available { font-size: 1.1em; font-weight: 700; }
        .carriage-available.green { color: #38a169; }
        .carriage-available.yellow { color: #d69e2e; }
        .carriage-available.red { color: #e53e3e; }
        .carriage-available.empty { color: #a0aec0; }

        /* Legend */
        .legend { display: flex; gap: 15px; justify-content: center; margin: 10px 0; flex-wrap: wrap; }
        .legend-item { display: flex; align-items: center; gap: 5px; color: #718096; font-size: 0.8em; }
        .legend-color { width: 14px; height: 14px; border-radius: 50%; border: 1px solid #e2e8f0; }
        .legend-color.free { background: #c6f6d5; border-color: #48bb78; }
        .legend-color.yellow { background: #fefcbf; border-color: #d69e2e; }
        .legend-color.occupied { background: #fed7d7; border-color: #fc8181; }
        .legend-color.sensor { background: #fff5f5; border-color: #fc8181; }

        /* Log */
        .log-container { background: #fff; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 15px; font-family: 'Courier New', monospace; font-size: 0.75em; height: 70px; overflow-y: auto; margin-top: 10px; box-shadow: 0 1px 3px rgba(0,0,0,0.1); }
        .log-entry { padding: 2px 0; border-bottom: 1px solid #f7fafc; color: #718096; }
        .log-entry:last-child { border-bottom: none; color: #2d3748; }

        .notification { position: fixed; bottom: 30px; right: 30px; padding: 12px 25px; border-radius: 6px; font-weight: 600; z-index: 1000; animation: slideUp 0.5s ease; box-shadow: 0 10px 40px rgba(0,0,0,0.15); }
        .notification.success { background: #48bb78; color: #fff; }
        .notification.error { background: #fc8181; color: #fff; }
        @keyframes slideUp { from { transform: translateY(100px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
        @keyframes slideDown { from { transform: translateY(0); opacity: 1; } to { transform: translateY(100px); opacity: 0; } }
        .notification.fade-out { animation: slideDown 0.5s ease forwards; }

        /* Responsive */
        @media (max-width: 768px) {
            .station-name { font-size: 1.5em; }
            .station-time { font-size: 1.2em; }
            .train-destination { font-size: 2.5em; }
            .train-time { font-size: 1.2em; }
            .train-status { font-size: 1em; }
            .train-track { font-size: 1.5em; }
            .train-carriage { min-width: 40px; padding: 4px 5px; }
            .train-carriage .icon { font-size: 1em; }
            .bike-dot { width: 9px; height: 9px; }
            .trains-container { flex-direction: column; gap: 15px; }
            .train-group { min-width: unset; }
            .train-carriage-list { grid-template-columns: repeat(4, 1fr); gap: 5px; }
            .carriage-item { padding: 6px 4px; }
            .carriage-available { font-size: 0.9em; }
        }

        @media (max-width: 480px) {
            .train-carriage-list { grid-template-columns: repeat(2, 1fr); }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Station Header -->
        <div class="station-header">
            <div><div class="station-name"># Lyngby Station <small>· Tog Information</small></div></div>
            <div style="text-align:right;">
                <div class="station-time" id="currentTime">--:--:--</div>
                <div class="station-date" id="currentDate">--/--/----</div>
            </div>
        </div>

        <!-- Train Board -->
        <div class="train-board">
            <div class="train-main">
                <span class="train-destination" id="trainDestination">Køge</span>
                <span class="train-via" id="trainVia">via Østerport</span>
                <span class="train-time" id="trainTime">10:30</span>
                <span class="train-status" id="trainStatus">I tid</span>
            </div>
            <div class="train-track">SPOR <span id="trainTrack">1</span></div>
            <div class="train-stops" id="trainStops"><strong>Næste stop:</strong> Valby · Carlsberg · Dybbølsbro · Hovedbanegården · Vesterport · Nørreport · Østerport · Nordhavn · Hellerup · Klampenborg</div>
            <div class="train-controls">
                <button class="btn" onclick="nextTrain()">⏭ Næste tog</button>
            </div>
        </div>

        <!-- Train Visualization - TWO TRAINS -->
        <div class="train-visualization">
            <div class="train-visual-label">🚆 TOG OPSTILLING · KLIK PÅ PRIKKER I VOGN 1 FOR AT PARKERE/TAGE CYKEL</div>
            <div class="trains-container" id="trainsContainer">
                <!-- Train 1 - Interactive Bike Visualization -->
                <div class="train-group">
                    <div class="train-group-title" id="train1Title">🚂 Cykelvisning</div>
                    <div class="train-visual" id="trainVisual1"></div>
                </div>
                <!-- Train 2 - Carriage List -->
                <div class="train-group">
                    <div class="train-group-title" id="train2Title">🚂 Oversigt</div>
                    <div class="train-carriage-list" id="trainCarriageList"></div>
                </div>
            </div>
        </div>

        <!-- Legend -->
        <div class="legend">
            <div class="legend-item"><div class="legend-color free"></div> Ledig (grøn)</div>
            <div class="legend-item"><div class="legend-color yellow"></div> Få pladser (gul)</div>
            <div class="legend-item"><div class="legend-color occupied"></div> Optaget (rød)</div>
            <div class="legend-item"><div class="legend-color sensor"></div> 🔴 Sensor vogn</div>
        </div>

        <!-- Log -->
        <div class="log-container" id="logContainer">
            <div class="log-entry">System startet...</div>
        </div>
    </div>

    <script>
        let currentStatus = null;
        let notificationTimeout = null;

        function updateClock() {
            const now = new Date();
            document.getElementById('currentTime').textContent = now.toTimeString().split(' ')[0];
            document.getElementById('currentDate').textContent = now.toLocaleDateString('da-DK');
        }
        setInterval(updateClock, 1000);
        updateClock();

        // ===== COLOR FUNCTION =====
        function getAvailabilityColor(available, total) {
            if (total === 0) return 'empty';
            const ratio = available / total;
            if (ratio === 0) return 'red';
            if (ratio <= 0.3) return 'yellow';
            return 'green';
        }

        async function fetchStatus() {
            try {
                const response = await fetch('/api/status');
                currentStatus = await response.json();
                updateUI(currentStatus);
            } catch (error) {
                console.error('Error:', error);
                setTimeout(fetchStatus, 5000);
            }
        }

        function updateUI(status) {
            if (!status) return;

            const train = status.trains[status.current_train || 0];
            document.getElementById('trainDestination').textContent = train.destination;
            document.getElementById('trainVia').textContent = train.via || '';
            document.getElementById('trainTime').textContent = train.time;
            document.getElementById('trainStatus').textContent = train.status;
            document.getElementById('trainTrack').textContent = train.track;
            document.getElementById('trainStops').innerHTML = `<strong>Næste stop:</strong> ${train.stops || '---'}`;

            renderTrainVisual(status);
            renderCarriageList(status);

            if (status.logs) {
                const container = document.getElementById('logContainer');
                container.innerHTML = status.logs.map(log => `<div class="log-entry">${log}</div>`).join('');
                container.scrollTop = container.scrollHeight;
            }
        }

        function renderTrainVisual(status) {
            const container = document.getElementById('trainVisual1');
            container.innerHTML = '';
            
            const carriages = [1,2,3,4,5,6,7,8];
            const icons = {1:'🚲',2:'🚃',3:'🚃',4:'🚲',5:'🚲',6:'🚃',7:'🚃',8:'🚲'};

            carriages.forEach(i => {
                const data = status.carriages[i];
                const div = document.createElement('div');
                const isSensor = i === 1;
                div.className = `train-carriage${isSensor ? ' sensor' : ''}`;

                if (data && data.total > 0) {
                    const avail = data.available;
                    const occ = data.occupied;
                    const color = getAvailabilityColor(avail, data.total);
                    const colorLabel = color === 'green' ? '🟢' : color === 'yellow' ? '🟡' : '🔴';
                    div.innerHTML = `
                        <div class="icon">${icons[i] || '🚃'}</div>
                        <div class="number">Vogn ${i}</div>
                        <div class="status"><span class="free">${colorLabel} ${avail}</span> / <span class="occupied">🔴 ${occ}</span></div>
                        <div class="bike-dots" id="dots-${i}"></div>
                    `;
                    const dotsContainer = div.querySelector('.bike-dots');
                    data.slots.forEach(slot => {
                        const dot = document.createElement('div');
                        dot.className = `bike-dot ${slot.occupied ? 'occupied' : 'free'}`;
                        dot.textContent = slot.slot;
                        if (isSensor) {
                            dot.dataset.slot = slot.slot;
                            dot.dataset.occupied = slot.occupied;
                            dot.onclick = () => toggleBike(1, parseInt(dot.dataset.slot), dot.dataset.occupied === 'true');
                        }
                        dotsContainer.appendChild(dot);
                    });
                } else {
                    div.innerHTML = `
                        <div class="icon">${icons[i] || '🚃'}</div>
                        <div class="number">Vogn ${i}</div>
                        <div class="no-bikes">—</div>
                    `;
                }
                container.appendChild(div);
            });
        }

        function renderCarriageList(status) {
            const container = document.getElementById('trainCarriageList');
            container.innerHTML = '';
            
            const icons = {1:'🚲',2:'🚃',3:'🚃',4:'🚲',5:'🚲',6:'🚃',7:'🚃',8:'🚲'};
            const labels = {1:'Sensor',2:'Vogn 2',3:'Vogn 3',4:'Vogn 4',5:'Vogn 5',6:'Vogn 6',7:'Vogn 7',8:'Vogn 8'};

            for (let i = 1; i <= 8; i++) {
                const data = status.carriages[i];
                const div = document.createElement('div');
                const isSensor = i === 1;
                div.className = `carriage-item${isSensor ? ' sensor-item' : ''}`;

                let availableText = '';
                let colorClass = 'empty';
                if (data && data.total > 0) {
                    const avail = data.available;
                    availableText = `${avail} ledige`;
                    colorClass = getAvailabilityColor(avail, data.total);
                } else {
                    availableText = '—';
                }

                div.innerHTML = `
                    <span class="carriage-icon-small">${icons[i] || '🚃'}</span>
                    <div class="carriage-label">${labels[i]}</div>
                    <div class="carriage-available ${colorClass}">${availableText}</div>
                `;
                container.appendChild(div);
            }
        }

        async function toggleBike(carriage, slot, isOccupied) {
            if (carriage !== 1) { showNotification('Kun vogn 1 kan styres', 'error'); return; }
            const endpoint = isOccupied ? `/api/take/${carriage}/${slot}` : `/api/park/${carriage}/${slot}`;
            try {
                const response = await fetch(endpoint);
                const result = await response.json();
                showNotification(result.message, result.success ? 'success' : 'error');
                if (result.success) await fetchStatus();
            } catch (error) {
                showNotification('Fejl ved handling', 'error');
            }
        }

        async function nextTrain() {
            try {
                const response = await fetch('/api/next_train');
                const result = await response.json();
                showNotification(`Viser: ${result.train.destination} ${result.train.time}`, 'success');
                await fetchStatus();
            } catch (error) {
                showNotification('Fejl ved skift af tog', 'error');
            }
        }

        function showNotification(message, type = 'success') {
            const existing = document.querySelector('.notification');
            if (existing) existing.remove();

            const notification = document.createElement('div');
            notification.className = `notification ${type}`;
            notification.textContent = message;
            document.body.appendChild(notification);

            clearTimeout(notificationTimeout);
            notificationTimeout = setTimeout(() => {
                notification.classList.add('fade-out');
                setTimeout(() => notification.remove(), 500);
            }, 3000);
        }

        fetchStatus();
        setInterval(fetchStatus, 3000);
    </script>
</body>
</html>
'''

# ===== ROUTES =====
@app.route('/')
def index():
    return HTML_TEMPLATE

@app.route('/api/status')
def get_status():
    return jsonify(system.get_status())

@app.route('/api/park/<int:carriage>/<int:slot>')
def park_bike(carriage, slot):
    return jsonify(system.park_bike(carriage, slot - 1))

@app.route('/api/take/<int:carriage>/<int:slot>')
def take_bike(carriage, slot):
    return jsonify(system.take_bike(carriage, slot - 1))

@app.route('/api/reset/<int:carriage>')
def reset_carriage(carriage):
    return jsonify(system.reset_carriage(carriage))

@app.route('/api/config/<int:carriage>/<int:total>')
def config_carriage(carriage, total):
    return jsonify(system.set_carriage_bikes(carriage, total))

@app.route('/api/next_train')
def next_train():
    system.next_train()
    return jsonify({"train": system.trains[system.current_train_index], "index": system.current_train_index})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)