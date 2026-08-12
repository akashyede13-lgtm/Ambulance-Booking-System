import folium
import geopy.distance
import math
import webbrowser
from geopy.geocoders import ArcGIS
import pymongo
nom = ArcGIS()

def generate_mapwithlist():

    # client = pymongo.MongoClient("mongodb://localhost:27017/")
    try:
        client = pymongo.MongoClient("mongodb+srv://vision:vision@BlitzMed.fmvuepr.mongodb.net/test", serverSelectionTimeoutMS=5000)
        mydb = client["ambulance"]
        mycol = mydb["hospital"]
    except Exception as e:
        print("MongoDB connection failed:", e)
        return


    loc = "19.2063, 72.8746"

    s = loc.split(',')
    lat = float(s[0].strip())
    lon = float(s[1].strip())
    coords_1 = (lat, lon)

    li1 = []
    li2 = []

    filcol = mycol.find()
    for z in filcol:
        # get lat/lon from DB and validate
        lat2 = z.get('latitude')
        lon2 = z.get('longitude')
        if lat2 is None or lon2 is None:
            continue
        try:
            lat2f = float(lat2)
            lon2f = float(lon2)
        except (TypeError, ValueError):
            continue

        coords_2 = (lat2f, lon2f)
        dis = geopy.distance.geodesic(coords_1, coords_2).km
        if dis < 100:
            li1.append({'longitude': lon2f,
                        'latitude': lat2f, 'Name': z.get('Health Facility Name', 'Unknown')})
            li2.append({'Name': z.get('Health Facility Name', 'Unknown'), 'Distance': int(dis*1.12)})


    # Map ka code
    hos_map = folium.Map(location=[lat, lon], zoom_start=12)

    fg = folium.FeatureGroup(name='vision')

    for i in li1:

        fg.add_child(folium.Marker(
            location=[i['latitude'], i['longitude']],popup=i['Name'], icon=folium.Icon(color='red', icon='hospital', prefix='fa'))) 

    fg.add_child(folium.Marker(
        location=[lat, lon], icon=folium.Icon(color='blue'),popup="Your Location"))


    hos_map.add_child(fg)

    hos_map.save('hos1map.html')

    # MAP END

    # List Ka Code
    li2.sort(key=lambda x: x["Distance"])
    tbl = ""
    c=0
    for y in li2:
        if c==8:
            break

        c=c+1
        # mark rows with hospital name so JS can capture clicks and prefill hospital
        a = "<tr class='hrow' data-hospital='%s'><td class='hfn'>%s<td>" %(y['Name'], y['Name'])
        b = "<td>%s</td></tr>" %y['Distance']
        tbl = tbl+a+b


    contents = '''<!DOCTYPE html>
    <html lang="en">
    <html>
    <head>
    <script src="https://kit.fontawesome.com/de9d45e1c6.js" crossorigin="anonymous"></script>
    <meta http-equiv="content-type">
    <link rel="stylesheet" href="mapliststyle.css">
    <title>Hospital</title>
    </head>
    <body>
    <div class="twoparts">
        <div class="container">
            <div class="containerhead">
                <label for="Search" class="label1">CHOOSE HOSPITAL</label>
                    <form action="" class="searchbar">
                    <input type="text" id="myinput" placeholder="Search Nearby Hospitals....." onkeyup="searchFun()">
                    </form>
            </div>
    <table  id="mytable">
    %s
    </table>
    <div class="button">
        <button id="bookBtn" type="button" class="btn">BOOK AMBULANCE</button>
        <button id="prevBookBtn" type="button" class="btn" style="margin-left:10px;background:#6c757d;color:#fff;">PREVIOUS BOOKINGS</button>
    </div>
    <div id="prevBookingDisplay" style="display:none; background:#fff; border:1px solid #ccc; padding:12px; margin-top:10px; position:relative; max-width:680px;">
        <button id="closePrevBookings" style="position:absolute; right:8px; top:8px; background:#dc3545; color:#fff; border:none; padding:6px 10px; cursor:pointer;">Close</button>
        <h3 style="margin-top:0;">Previous Bookings</h3>
        <div id="bookingsList" style="max-height:340px; overflow:auto; padding-right:6px;"></div>
        <div id="noBookingsMsg" style="display:none; color:#666;">No previous bookings found.</div>
    </div>

    <!-- Booking Form Modal -->
    <div id="bookingModal" style="display:none; position:fixed; top:0; left:0; width:100%%; height:100%%; background:rgba(0,0,0,0.5); z-index:10000; justify-content:center; align-items:center;">
        <div style="background:#fff; border-radius:15px; padding:30px; max-width:500px; width:90%%; max-height:90vh; overflow:auto; box-shadow:0 10px 40px rgba(0,0,0,0.3); position:relative;">
            <button id="closeBookingModal" style="position:absolute; right:15px; top:15px; background:transparent; border:none; font-size:24px; cursor:pointer; color:#666;">&times;</button>
            <h2 style="margin-top:0; margin-bottom:20px; color:#e50914;">Book Ambulance</h2>
            <form id="bookingForm">
                <div style="margin-bottom:20px;">
                    <label style="display:block; margin-bottom:8px; font-weight:bold; color:#333;">Patient Name *</label>
                    <input type="text" id="bookingName" required style="width:100%%; padding:12px; border:2px solid #ddd; border-radius:8px; font-size:16px; box-sizing:border-box;">
                </div>
                <div style="margin-bottom:20px;">
                    <label style="display:block; margin-bottom:8px; font-weight:bold; color:#333;">Email *</label>
                    <input type="email" id="bookingEmail" required style="width:100%%; padding:12px; border:2px solid #ddd; border-radius:8px; font-size:16px; box-sizing:border-box;">
                </div>
                <div style="margin-bottom:20px;">
                    <label style="display:block; margin-bottom:8px; font-weight:bold; color:#333;">Phone Number *</label>
                    <input type="tel" id="bookingPhone" required style="width:100%%; padding:12px; border:2px solid #ddd; border-radius:8px; font-size:16px; box-sizing:border-box;" placeholder="Enter 10-digit phone number">
                </div>
                <div style="margin-bottom:20px; padding:12px; background:#f0f0f0; border-radius:8px;">
                    <label style="display:block; margin-bottom:8px; font-weight:bold; color:#333;">Selected Hospital</label>
                    <div id="selectedHospitalDisplay" style="color:#666; font-style:italic;">No hospital selected</div>
                </div>
                <div style="display:flex; gap:10px; margin-top:25px;">
                    <button type="button" id="cancelBookingBtn" style="flex:1; padding:12px; background:#6c757d; color:#fff; border:none; border-radius:8px; font-size:16px; cursor:pointer; font-weight:bold;">Cancel</button>
                    <button type="submit" id="submitBookingBtn" style="flex:1; padding:12px; background:#e50914; color:#fff; border:none; border-radius:8px; font-size:16px; cursor:pointer; font-weight:bold;">Confirm Booking</button>
                </div>
            </form>
        </div>
    </div>
        </div>
        <div class = container2>
            <iframe src="hos1map.html" width="1700px" height="900" >
        </iframe>
        </div>

        </div>
        <script>
            const searchFun = () => {
                let filter = document.getElementById('myinput').value.toUpperCase();

                let myTable = document.getElementById('mytable');

                let tr = myTable.getElementsByTagName('tr');

                for (var i = 0; i < tr.length; i++) {
                    let td = tr[i].getElementsByTagName('td')[0];

                    if (td) {
                        let textvalue = td.textContent || td.innerHTML;

                        if (textvalue.toUpperCase().indexOf(filter) > -1) {
                            tr[i].style.display = "";
                        }
                        else 
                        {
                            tr[i].style.display = "none";
                        }
                    }
                }
            }
            </script>
            <script>
            document.addEventListener('DOMContentLoaded', function(){
                const bookBtn = document.getElementById('bookBtn');
                const bookingModal = document.getElementById('bookingModal');
                const closeBookingModal = document.getElementById('closeBookingModal');
                const cancelBookingBtn = document.getElementById('cancelBookingBtn');
                const bookingForm = document.getElementById('bookingForm');
                const selectedHospitalDisplay = document.getElementById('selectedHospitalDisplay');
                const bookingName = document.getElementById('bookingName');
                const bookingEmail = document.getElementById('bookingEmail');
                const bookingPhone = document.getElementById('bookingPhone');

                // Pre-fill form with sessionStorage data if available
                function updateBookingForm(){
                    const username = sessionStorage.getItem('username');
                    const useremail = sessionStorage.getItem('useremail');
                    const selectedHospital = sessionStorage.getItem('selectedHospital');
                    
                    if(username) bookingName.value = username;
                    if(useremail) bookingEmail.value = useremail;
                    if(selectedHospital){
                        selectedHospitalDisplay.textContent = selectedHospital;
                        selectedHospitalDisplay.style.color = '#e50914';
                        selectedHospitalDisplay.style.fontStyle = 'normal';
                        selectedHospitalDisplay.style.fontWeight = 'bold';
                    } else {
                        selectedHospitalDisplay.textContent = 'Please select a hospital from the list above';
                        selectedHospitalDisplay.style.color = '#dc3545';
                    }
                }

                // Show booking modal
                if(bookBtn){
                    bookBtn.addEventListener('click', function(){
                        updateBookingForm();
                        bookingModal.style.display = 'flex';
                    });
                }

                // Close modal handlers
                if(closeBookingModal){
                    closeBookingModal.addEventListener('click', function(){
                        bookingModal.style.display = 'none';
                    });
                }

                if(cancelBookingBtn){
                    cancelBookingBtn.addEventListener('click', function(){
                        bookingModal.style.display = 'none';
                    });
                }

                // Close modal when clicking outside
                if(bookingModal){
                    bookingModal.addEventListener('click', function(e){
                        if(e.target === bookingModal){
                            bookingModal.style.display = 'none';
                        }
                    });
                }

                // Handle form submission
                if(bookingForm){
                    bookingForm.addEventListener('submit', async function(e){
                        e.preventDefault();
                        
                        const name = bookingName.value.trim();
                        const email = bookingEmail.value.trim();
                        const phone = bookingPhone.value.trim();
                        const hospital = sessionStorage.getItem('selectedHospital') || '';

                        if(!name || !email || !phone){
                            alert('Please fill in all required fields');
                            return;
                        }

                        // Validate phone number (basic check)
                        if(phone.length < 10){
                            alert('Please enter a valid phone number (at least 10 digits)');
                            return;
                        }

                        // Show loading state
                        const submitBtn = document.getElementById('submitBookingBtn');
                        const originalText = submitBtn.textContent;
                        submitBtn.disabled = true;
                        submitBtn.textContent = 'Processing...';

                        try{
                            const res = await fetch('http://127.0.0.1:8000/book', {
                                method: 'POST',
                                headers: {'Content-Type': 'application/json'},
                                body: JSON.stringify({name, email, phone, hospital})
                            });
                            
                            if(!res.ok){ 
                                const e = await res.json().catch(()=>null); 
                                alert(e?.detail || 'Booking failed'); 
                                submitBtn.disabled = false;
                                submitBtn.textContent = originalText;
                                return; 
                            }
                            
                            const data = await res.json();
                            sessionStorage.setItem('lastBooking', JSON.stringify(data.booking));
                            window.location = 'confirmation.html';
                        }catch(err){ 
                            console.error('Booking error', err); 
                            alert('Booking error: '+err.message); 
                            submitBtn.disabled = false;
                            submitBtn.textContent = originalText;
                        }
                    });
                }

                // Update hospital display when hospital is selected
                document.querySelectorAll('.hrow').forEach(function(r){
                    r.addEventListener('click', function(){
                        // Remove previous selection highlight
                        document.querySelectorAll('.hrow').forEach(function(row){
                            row.style.backgroundColor = '';
                            row.style.border = '';
                        });
                        
                        // Highlight selected row
                        this.style.backgroundColor = '#e8f5e9';
                        this.style.border = '2px solid #e50914';
                        
                        var hospital = this.dataset.hospital;
                        if(hospital) {
                            sessionStorage.setItem('selectedHospital', hospital);
                            if(selectedHospitalDisplay){
                                selectedHospitalDisplay.textContent = hospital;
                                selectedHospitalDisplay.style.color = '#e50914';
                                selectedHospitalDisplay.style.fontStyle = 'normal';
                                selectedHospitalDisplay.style.fontWeight = 'bold';
                            }
                        }
                    });
                });

                // Previous bookings functionality
                const prevBtn = document.getElementById('prevBookBtn');
                if(prevBtn){
                  prevBtn.addEventListener('click', async function(){
                    let email = sessionStorage.getItem('useremail') || prompt('Enter email to view previous bookings:');
                    if(!email){ return; }
                    try{
                      const res = await fetch(`http://127.0.0.1:8000/bookings?email=${encodeURIComponent(email)}`);
                      if(!res.ok){ const e = await res.json().catch(()=>null); alert(e?.detail || 'Failed to fetch bookings'); return; }
                      const data = await res.json();
                      const bookings = data.bookings || [];
                      const disp = document.getElementById('prevBookingDisplay');
                      const list = document.getElementById('bookingsList');
                      const noMsg = document.getElementById('noBookingsMsg');
                      list.innerHTML = '';
                      if(bookings.length === 0){
                        noMsg.style.display = 'block';
                        disp.style.display = 'block';
                        return;
                      }
                      noMsg.style.display = 'none';
                      // show newest first
                      const items = bookings.slice().reverse();
                      items.forEach((b,i)=>{
                        const item = document.createElement('div');
                        item.style.padding = '10px';
                        item.style.borderBottom = '1px solid #eee';
                        const html = `
                          <strong>Booking ID:</strong> ${b.booking_id}<br>
                          <strong>Name:</strong> ${b.name} &nbsp; <strong>Phone:</strong> ${b.phone}<br>
                          <strong>Hospital:</strong> ${b.hospital || 'Unknown'} &nbsp; <strong>Ambulance:</strong> ${b.ambulance_type || 'Standard'}<br>
                          <strong>Driver:</strong> ${b.driver?.name || '-'} (${b.driver?.phone || '-'})
                        `;
                        item.innerHTML = html;
                        list.appendChild(item);
                      });
                      disp.style.display = 'block';
                    }catch(err){ console.error(err); alert('Error fetching bookings: '+err.message); }
                  });

                  const closeBtn = document.getElementById('closePrevBookings');
                  if(closeBtn){
                    closeBtn.addEventListener('click', function(e){
                      document.getElementById('prevBookingDisplay').style.display = 'none';
                    });
                  }
                }
            });
            </script>
    </body>
    </html>
    ''' % (tbl)

    filename = 'info.html'

    # List Code End


    def main(contents, filename):
        output = open(filename, "w")
        output.write(str(contents))
        output.close()


    main(contents, filename)

    webbrowser.open(filename)
    