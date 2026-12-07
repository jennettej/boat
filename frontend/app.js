'use strict';

const DRAFT_KEY = 'boat-python-draft-v1';
const tabs = Array.from(document.querySelectorAll('[data-tab]'));
const nameInput = document.getElementById('passenger-name');
const partyInput = document.getElementById('party-size');
const informationError = document.getElementById('information-error');
const selectionError = document.querySelector('.selection-error');
const announce = document.getElementById('announcements');
let currentView = 'information';
let configuration = null;
let overview = null;
let seatIds = [];
let seatsById = new Map();
let storageAvailable = true;
let purchasing = false;
let stateRequest = null;

function readDraft() {
  const empty = { passenger: '', partySize: 2, selected: [], receipt: null, pending: null };
  try {
    const saved = JSON.parse(localStorage.getItem(DRAFT_KEY));
    if (!saved || typeof saved !== 'object') return empty;
    return {
      passenger: typeof saved.passenger === 'string' ? saved.passenger.slice(0, 80) : '',
      partySize: Number.isInteger(saved.partySize) && saved.partySize >= 1 && saved.partySize <= 156 ? saved.partySize : 2,
      selected: Array.isArray(saved.selected) ? Array.from(new Set(saved.selected.filter(seat => typeof seat === 'string'))) : [],
      receipt: saved.receipt && typeof saved.receipt.name === 'string' && Array.isArray(saved.receipt.seats) && Number.isFinite(saved.receipt.total) ? saved.receipt : null,
      pending: saved.pending && typeof saved.pending.id === 'string' && typeof saved.pending.fingerprint === 'string' ? saved.pending : null,
    };
  } catch {
    storageAvailable = false;
    return empty;
  }
}

let state = readDraft();

function saveDraft() {
  try {
    localStorage.setItem(DRAFT_KEY, JSON.stringify(state));
  } catch {
    storageAvailable = false;
  }
  document.getElementById('storage-notice').hidden = storageAvailable;
}

function money(value) {
  return '$' + value.toFixed(2);
}

function priceOf(seat) {
  return seatsById.get(seat).price;
}

function totalOf(seats) {
  return seats.reduce((sum, seat) => sum + priceOf(seat), 0);
}

function ordered(seats) {
  const selected = new Set(seats);
  return seatIds.filter(seat => selected.has(seat));
}

function setError(element, text = '') {
  element.textContent = text;
  element.hidden = !text;
}

function connectionMessage(message = '', error = false) {
  const notice = document.getElementById('connection-notice');
  notice.hidden = !message;
  notice.dataset.error = String(error);
  document.getElementById('connection-text').textContent = message;
  document.getElementById('retry-connection').hidden = !error;
}

async function requestApi(path, payload) {
  const options = { cache: 'no-store' };
  if (payload) {
    options.method = 'POST';
    options.headers = { 'Content-Type': 'application/json' };
    options.body = JSON.stringify(payload);
  }
  const response = await fetch(path, options);
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error('Python returned an unreadable response. Check the server terminal.');
  }
  if (!response.ok) {
    const error = new Error(data.detail?.message || 'Python could not complete this request.');
    error.status = response.status;
    throw error;
  }
  return data;
}

function applyServerState(snapshot) {
  const firstLoad = !configuration;
  configuration = snapshot.config;
  overview = snapshot.overview;
  seatIds = snapshot.seats.map(seat => seat.id);
  seatsById = new Map(snapshot.seats.map(seat => [seat.id, seat]));
  state.partySize = Math.min(state.partySize, configuration.capacity);
  state.selected = state.selected.filter(seat => seatsById.has(seat) && (state.pending || !seatsById.get(seat).sold));
  if (state.receipt && !state.receipt.seats.every(seat => seatsById.get(seat)?.sold)) state.receipt = null;
  partyInput.max = configuration.capacity;
  if (firstLoad) createSeatMap();
  document.getElementById('choose-seats').disabled = false;
  saveDraft();
  refresh();
}

async function syncState() {
  if (stateRequest) return stateRequest;
  stateRequest = (async () => {
    try {
      const snapshot = await requestApi('/api/state');
      applyServerState(snapshot);
      connectionMessage();
      return true;
    } catch (error) {
      connectionMessage('Python is unavailable. Run server.py and open http://127.0.0.1:8000, then retry.', true);
      return false;
    } finally {
      stateRequest = null;
    }
  })();
  return stateRequest;
}

function updateInformationFields() {
  nameInput.value = state.passenger;
  partyInput.value = state.partySize;
}

function invalidatePending() {
  state.pending = null;
}

function captureInformation(requireName = false) {
  if (!configuration) return false;
  const passenger = nameInput.value.trim();
  const amount = Number(partyInput.value);
  if (!Number.isInteger(amount) || amount < 1 || amount > configuration.capacity) {
    setError(informationError, 'Choose a number of people from 1 to ' + configuration.capacity + '.');
    partyInput.setAttribute('aria-invalid', 'true');
    partyInput.focus();
    return false;
  }
  if (requireName && !passenger) {
    setError(informationError, 'Enter a passenger name to continue.');
    nameInput.setAttribute('aria-invalid', 'true');
    nameInput.focus();
    return false;
  }
  if (passenger !== state.passenger || amount !== state.partySize) invalidatePending();
  state.passenger = passenger;
  state.partySize = amount;
  nameInput.removeAttribute('aria-invalid');
  partyInput.removeAttribute('aria-invalid');
  setError(informationError);
  saveDraft();
  return true;
}

async function setView(view, focusTab = false) {
  if (purchasing) return;
  if (currentView === 'information' && view !== 'information' && !captureInformation()) return;
  currentView = view;
  tabs.forEach(tab => {
    const active = tab.dataset.tab === view;
    tab.setAttribute('aria-selected', String(active));
    tab.tabIndex = active ? 0 : -1;
    document.getElementById(tab.getAttribute('aria-controls')).hidden = !active;
  });
  if (view === 'information') updateInformationFields();
  refresh();
  if (focusTab) document.getElementById('tab-' + view).focus();
  if (view !== 'information') await syncState();
}

function createSeatMap() {
  const fragment = document.createDocumentFragment();
  for (const row of configuration.rows) {
    const line = document.createElement('div');
    line.className = 'seat-row';
    line.setAttribute('role', 'group');
    line.setAttribute('aria-label', 'Row ' + row);
    for (let column = 1; column <= configuration.seats_per_row; column += 1) {
      if (column === 3 || column === 5) {
        const aisle = document.createElement('span');
        aisle.setAttribute('aria-hidden', 'true');
        line.append(aisle);
      }
      const seat = row + column;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'seat';
      button.dataset.seat = seat;
      button.textContent = seat;
      line.append(button);
    }
    fragment.append(line);
  }
  document.getElementById('seat-map').replaceChildren(fragment);
}

function refreshSeatMap() {
  const selected = new Set(state.selected);
  document.querySelectorAll('[data-seat]').forEach(button => {
    const seat = seatsById.get(button.dataset.seat);
    const status = seat.sold ? 'Sold' : selected.has(seat.id) ? 'Selected' : 'Available';
    const label = seat.id + ' · ' + (seat.window ? 'Window seat' : 'Standard seat') + ' · ' + money(seat.price) + ' · ' + status;
    button.disabled = seat.sold || purchasing;
    button.setAttribute('aria-pressed', String(selected.has(seat.id)));
    button.setAttribute('aria-label', label);
    button.title = label;
  });
}

function renderCart(containerId, removable) {
  const container = document.getElementById(containerId);
  container.replaceChildren();
  if (!state.selected.length) {
    const empty = document.createElement('p');
    empty.className = 'empty-cart';
    empty.textContent = 'Pick a seat. Your tickets will appear here.';
    container.append(empty);
    return;
  }
  const list = document.createElement('ul');
  list.className = 'cart-items';
  ordered(state.selected).forEach(seat => {
    const item = document.createElement('li');
    item.className = 'cart-item';
    const details = document.createElement('div');
    const name = document.createElement('strong');
    name.textContent = 'Seat ' + seat;
    const fare = document.createElement('small');
    fare.textContent = seatsById.get(seat).window ? 'Window seat' : 'Standard seat';
    details.append(name, fare);
    const cost = document.createElement('span');
    cost.className = 'item-price';
    cost.textContent = money(priceOf(seat));
    if (removable) {
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.className = 'remove-seat';
      remove.dataset.remove = seat;
      remove.setAttribute('aria-label', 'Remove seat ' + seat);
      remove.textContent = '×';
      cost.append(remove);
    }
    item.append(details, cost);
    list.append(item);
  });
  container.append(list);
}

function refreshOverview() {
  const count = overview.seats_sold;
  const ready = overview.tour_proceeds;
  document.getElementById('sold-stat').textContent = count;
  document.getElementById('percent-stat').textContent = overview.percentage_sold.toFixed(1) + '%';
  document.getElementById('revenue-stat').textContent = money(overview.total_revenue);
  document.getElementById('progress-count').textContent = count + ' / ' + configuration.capacity;
  document.getElementById('sales-progress').setAttribute('aria-valuenow', count);
  document.getElementById('sales-fill').style.width = overview.percentage_sold + '%';
  document.getElementById('departure-icon').textContent = ready ? '✓' : '!';
  document.getElementById('departure-title').textContent = ready ? 'This boat will depart!' : 'Waiting for more bookings.';
  const missing = overview.minimum_sales - count;
  document.getElementById('departure-detail').textContent = ready ? 'At least 50% of the boat is sold. Departure requirement met.' : missing + ' more ' + (missing === 1 ? 'ticket is' : 'tickets are') + ' needed to meet the ' + overview.minimum_sales + '-seat minimum.';
  document.getElementById('overview-cart').textContent = state.selected.length + ' seats in your cart · ' + money(totalOf(state.selected)) + ' · awaiting purchase';
}

function refreshCheckout() {
  const receipt = state.receipt;
  document.getElementById('checkout-review').hidden = Boolean(receipt);
  document.getElementById('purchase-success').hidden = !receipt;
  if (receipt) {
    document.getElementById('receipt-name').textContent = receipt.name;
    document.getElementById('receipt-seats').textContent = 'Seats ' + receipt.seats.join(', ');
    document.getElementById('receipt-total').textContent = receipt.seats.length + ' tickets · ' + money(receipt.total);
    return;
  }
  document.getElementById('checkout-name').textContent = state.passenger || 'Passenger name needed';
  document.getElementById('checkout-guests').textContent = state.partySize + (state.partySize === 1 ? ' person' : ' people');
  renderCart('checkout-cart-items', false);
  document.getElementById('checkout-total').textContent = money(totalOf(state.selected));
  const errors = [];
  if (!state.passenger) errors.push('Add your passenger name in Information.');
  if (state.selected.length !== state.partySize) errors.push('Choose ' + state.partySize + ' seats for your party. Currently selected ' + state.selected.length + '.');
  setError(document.getElementById('checkout-error'), errors.join(' '));
  const purchaseButton = document.getElementById('purchase-button');
  purchaseButton.disabled = purchasing || errors.length > 0;
  purchaseButton.textContent = purchasing ? 'Confirming booking…' : 'Confirm booking';
}

function refresh() {
  if (!configuration) return;
  const count = state.selected.length;
  document.getElementById('cart-count').textContent = count;
  document.getElementById('cart-count').hidden = !count;
  document.getElementById('selection-count').textContent = count + ' / ' + state.partySize;
  document.getElementById('cart-progress').textContent = count + ' of ' + state.partySize + ' seats selected';
  document.getElementById('seat-total').textContent = money(totalOf(state.selected));
  document.querySelector('[data-empty-cart]').hidden = !count;
  renderCart('seat-cart-items', true);
  refreshSeatMap();
  refreshOverview();
  refreshCheckout();
}

function selectSeat(seat) {
  if (purchasing || seatsById.get(seat).sold) return;
  const index = state.selected.indexOf(seat);
  if (index >= 0) state.selected.splice(index, 1);
  else if (state.selected.length < state.partySize) {
    state.selected.push(seat);
    state.receipt = null;
  } else {
    setError(selectionError, 'Your party has ' + state.partySize + ' people. Update Information to choose more seats.');
    return;
  }
  invalidatePending();
  setError(selectionError);
  saveDraft();
  refresh();
  announce.textContent = 'Seat ' + seat + (state.selected.includes(seat) ? ' selected. ' : ' removed. ') + 'Total ' + money(totalOf(state.selected)) + '.';
}

function newRequestId() {
  if (crypto.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 15) | 64;
  bytes[8] = (bytes[8] & 63) | 128;
  const hex = Array.from(bytes, value => value.toString(16).padStart(2, '0')).join('');
  return [hex.slice(0, 8), hex.slice(8, 12), hex.slice(12, 16), hex.slice(16, 20), hex.slice(20)].join('-');
}

async function purchase() {
  if (purchasing || !state.passenger || state.selected.length !== state.partySize || !state.selected.length) return;
  const fingerprint = JSON.stringify([state.passenger, state.partySize, ordered(state.selected)]);
  if (!state.pending || state.pending.fingerprint !== fingerprint) state.pending = { id: newRequestId(), fingerprint };
  saveDraft();
  purchasing = true;
  refresh();
  try {
    const result = await requestApi('/api/purchase', {
      passenger: state.passenger, party_size: state.partySize,
      seats: ordered(state.selected), request_id: state.pending.id,
    });
    state.receipt = result.receipt;
    state.selected = [];
    state.pending = null;
    applyServerState(result);
    announce.textContent = 'Purchase confirmed by Python. Your tickets are now sold.';
    document.querySelector('#purchase-success [data-view="seats"]').focus();
  } catch (error) {
    if (error.status && error.status < 500) {
      state.pending = null;
      await syncState();
    }
    setError(document.getElementById('checkout-error'), error.status ? error.message : 'Could not confirm the response. Check that Python is running, then retry the same booking.');
    saveDraft();
  } finally {
    purchasing = false;
    document.getElementById('purchase-button').disabled = !state.passenger || state.selected.length !== state.partySize || !state.selected.length;
    document.getElementById('purchase-button').textContent = 'Confirm booking';
    refreshSeatMap();
  }
}

tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => setView(tab.dataset.tab));
  tab.addEventListener('keydown', event => {
    let target;
    if (event.key === 'ArrowRight') target = tabs[(index + 1) % tabs.length];
    if (event.key === 'ArrowLeft') target = tabs[(index - 1 + tabs.length) % tabs.length];
    if (event.key === 'Home') target = tabs[0];
    if (event.key === 'End') target = tabs[tabs.length - 1];
    if (target) {
      event.preventDefault();
      setView(target.dataset.tab, true);
    }
  });
});

document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => setView(button.dataset.view, true)));

document.getElementById('information-form').addEventListener('submit', event => {
  event.preventDefault();
  if (captureInformation(true)) setView('seats', true);
});

nameInput.addEventListener('input', () => {
  state.passenger = nameInput.value.trim();
  invalidatePending();
  nameInput.removeAttribute('aria-invalid');
  setError(informationError);
  saveDraft();
});

partyInput.addEventListener('input', () => {
  const amount = Number(partyInput.value);
  if (Number.isInteger(amount) && amount >= 1 && amount <= (configuration?.capacity || 156)) {
    state.partySize = amount;
    invalidatePending();
    partyInput.removeAttribute('aria-invalid');
    setError(informationError);
    saveDraft();
  }
});

document.querySelectorAll('[data-quantity]').forEach(button => button.addEventListener('click', () => {
  const entered = Number(partyInput.value);
  const amount = Number.isInteger(entered) && entered >= 1 ? entered : state.partySize;
  state.partySize = Math.min(configuration?.capacity || 156, Math.max(1, amount + Number(button.dataset.quantity)));
  partyInput.value = state.partySize;
  invalidatePending();
  setError(informationError);
  saveDraft();
}));

document.getElementById('seat-map').addEventListener('click', event => {
  const button = event.target.closest('[data-seat]');
  if (button && !button.disabled) selectSeat(button.dataset.seat);
});

document.getElementById('seat-cart-items').addEventListener('click', event => {
  const button = event.target.closest('[data-remove]');
  if (!button || purchasing) return;
  selectSeat(button.dataset.remove);
  document.querySelector('[data-view="checkout"]').focus();
});

document.querySelector('[data-empty-cart]').addEventListener('click', () => {
  if (purchasing) return;
  state.selected = [];
  invalidatePending();
  setError(selectionError);
  saveDraft();
  refresh();
  document.querySelector('[data-view="checkout"]').focus();
  announce.textContent = 'Your cart is empty.';
});

document.getElementById('purchase-button').addEventListener('click', purchase);
document.getElementById('retry-connection').addEventListener('click', syncState);
document.getElementById('new-booking').addEventListener('click', () => {
  state = { passenger: '', partySize: 2, selected: [], receipt: null, pending: null };
  saveDraft();
  setView('information', true);
  nameInput.focus();
});

window.addEventListener('focus', () => {
  if (configuration && !purchasing) syncState();
});

updateInformationFields();
syncState();
