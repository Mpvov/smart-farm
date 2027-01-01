import React, { useEffect, useState } from 'react';
import { useFarmStore } from '../../store/useFarmStore';
import { apiFetch, deleteFarm, deleteZone, updateFarm, updateZone } from '../../lib/api';
import { Zone, Farm } from '../../types';
import { Sprout, Plus, MapPin, Cpu, Activity, Building2, Pencil, Trash2, X } from 'lucide-react';
import { toast } from 'sonner';
import { Tooltip } from '../ui/Tooltip';

export const FarmZoneScreen: React.FC = () => {
  const {
    activeFarmId,
    activeZoneId,
    defaultFarmId,
    setActiveFarmId,
    setActiveZoneId,
    setDefaultFarmId,
    setActiveScreen,
  } = useFarmStore();
  const [zones, setZones] = useState<Zone[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);

  // New farm form
  const [showFarmForm, setShowFarmForm] = useState(false);
  const [farmName, setFarmName] = useState('');
  const [farmLocation, setFarmLocation] = useState('');
  const [farmArea, setFarmArea] = useState<number>(2000);
  const [creatingFarm, setCreatingFarm] = useState(false);

  // New zone form
  const [name, setName] = useState('');
  const [cropType, setCropType] = useState('');
  const [areaM2, setAreaM2] = useState<number>(500);
  const [desc, setDesc] = useState('');
  const [loading, setLoading] = useState(false);

  // Edit farm modal
  const [editingFarm, setEditingFarm] = useState<Farm | null>(null);
  const [editFarmName, setEditFarmName] = useState('');
  const [editFarmLocation, setEditFarmLocation] = useState('');
  const [editFarmArea, setEditFarmArea] = useState<number>(1000);
  const [savingFarm, setSavingFarm] = useState(false);

  // Edit zone modal
  const [editingZone, setEditingZone] = useState<Zone | null>(null);
  const [editZoneName, setEditZoneName] = useState('');
  const [editZoneCrop, setEditZoneCrop] = useState('');
  const [editZoneArea, setEditZoneArea] = useState<number>(500);
  const [editZoneDesc, setEditZoneDesc] = useState('');
  const [savingZone, setSavingZone] = useState(false);

  const loadData = async () => {
    try {
      const fRes = await apiFetch<{ data: Farm[] }>('/farms');
      setFarms(fRes.data);
      const targetFarmId = activeFarmId || fRes.data[0]?.id;
      if (targetFarmId) {
        const zRes = await apiFetch<{ data: Zone[] }>(`/farms/${targetFarmId}/zones`);
        setZones(zRes.data);
      }
    } catch {
      toast.error('Lỗi tải dữ liệu nông trại');
    }
  };

  useEffect(() => {
    loadData();
  }, [activeFarmId]);

  useEffect(() => {
    if (!editingFarm && !editingZone) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setEditingFarm(null);
        setEditingZone(null);
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => document.removeEventListener('keydown', handleKeyDown);
  }, [editingFarm, editingZone]);

  const openEditFarm = (f: Farm) => {
    setEditingFarm(f);
    setEditFarmName(f.name);
    setEditFarmLocation(f.location);
    setEditFarmArea(f.total_area);
  };

  const handleSaveFarm = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingFarm) return;
    setSavingFarm(true);
    try {
      await updateFarm(editingFarm.id, {
        name: editFarmName.trim(),
        location: editFarmLocation.trim(),
        total_area: Number(editFarmArea),
      });
      toast.success('Đã cập nhật nông trại');
      setEditingFarm(null);
      loadData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi cập nhật nông trại');
    } finally {
      setSavingFarm(false);
    }
  };

  const handleDeleteFarm = async (f: Farm) => {
    if (!window.confirm(`Xóa nông trại "${f.name}"? (Chỉ xóa được khi không còn phân khu đang hoạt động)`)) {
      return;
    }
    try {
      await deleteFarm(f.id);
      toast.success('Đã xóa nông trại');
      if (defaultFarmId === f.id) setDefaultFarmId(null);
      const remaining = farms.filter((item) => item.id !== f.id);
      if (activeFarmId === f.id) {
        if (remaining.length > 0) setActiveFarmId(remaining[0].id);
        else setZones([]);
      }
      loadData();
    } catch (err: any) {
      toast.error(err.message || 'Không thể xóa nông trại');
    }
  };

  const openEditZone = (z: Zone) => {
    setEditingZone(z);
    setEditZoneName(z.name);
    setEditZoneCrop(z.crop_type);
    setEditZoneArea(z.area_m2);
    setEditZoneDesc(z.description || '');
  };

  const handleSaveZone = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingZone) return;
    setSavingZone(true);
    try {
      await updateZone(editingZone.id, {
        name: editZoneName.trim(),
        crop_type: editZoneCrop.trim(),
        area_m2: Number(editZoneArea),
        description: editZoneDesc.trim(),
      });
      toast.success('Đã cập nhật phân khu');
      setEditingZone(null);
      loadData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi cập nhật phân khu');
    } finally {
      setSavingZone(false);
    }
  };

  const handleDeleteZone = async (z: Zone) => {
    if (!window.confirm(`Xóa phân khu "${z.name}"? (Chỉ xóa được khi không còn thiết bị/lịch trình đang hoạt động)`)) {
      return;
    }
    try {
      await deleteZone(z.id);
      toast.success('Đã xóa phân khu canh tác');
      if (activeZoneId === z.id) {
        const remaining = zones.filter((item) => item.id !== z.id);
        if (remaining.length > 0) setActiveZoneId(remaining[0].id);
      }
      loadData();
    } catch (err: any) {
      toast.error(err.message || 'Không thể xóa phân khu');
    }
  };

  const handleCreateFarm = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreatingFarm(true);
    try {
      const res = await apiFetch<{ data: { id: number } }>('/farms', {
        method: 'POST',
        body: JSON.stringify({
          name: farmName.trim(),
          location: farmLocation.trim(),
          total_area: Number(farmArea),
        }),
      });
      toast.success('Đã tạo nông trại mới');
      setFarmName('');
      setFarmLocation('');
      setFarmArea(2000);
      setShowFarmForm(false);
      if (res.data?.id) {
        setActiveFarmId(res.data.id);
      } else {
        loadData();
      }
    } catch (err: any) {
      toast.error(err.message || 'Lỗi tạo nông trại');
    } finally {
      setCreatingFarm(false);
    }
  };

  const handleCreateZone = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await apiFetch(`/farms/${activeFarmId}/zones`, {
        method: 'POST',
        body: JSON.stringify({
          name: name.trim(),
          crop_type: cropType.trim(),
          area_m2: Number(areaM2),
          description: desc.trim(),
        }),
      });
      toast.success('Đã tạo phân khu canh tác mới');
      setName('');
      setCropType('');
      setDesc('');
      loadData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi tạo khu vực');
    } finally {
      setLoading(false);
    }
  };

  const activeFarm = farms.find((f) => f.id === activeFarmId);

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2">
            <Sprout className="w-5 h-5 text-emerald-400" />
            <span>Quản trị Nông trại & Phân khu Canh tác (Zones)</span>
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Cấu trúc phân cấp Farm → Zone → Cây trồng chuyên canh (1 Crop/Zone)
          </p>
        </div>

        <Tooltip
          title="Thêm Nông trại mới"
          description="Mở biểu mẫu tạo thêm trang trại mới trong hệ thống."
        >
          <button
            type="button"
            onClick={() => setShowFarmForm((prev) => !prev)}
            className="min-h-[44px] inline-flex items-center justify-center gap-2 px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold rounded-xl transition active:scale-[0.98]"
          >
            <Plus className="w-4 h-4" />
            <span>{showFarmForm ? 'Đóng biểu mẫu Farm' : 'Thêm Nông trại'}</span>
          </button>
        </Tooltip>
      </div>

      {/* Form thêm Farm (collapsible) */}
      {showFarmForm && (
        <div className="bg-slate-900 border border-emerald-500/30 rounded-2xl p-6 shadow-sm">
          <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2 mb-4">
            <Building2 className="w-4 h-4 text-emerald-400" />
            <span>Tạo Nông trại Mới</span>
          </h3>
          <form onSubmit={handleCreateFarm} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Tên nông trại</label>
              <input
                type="text"
                required
                value={farmName}
                onChange={(e) => setFarmName(e.target.value)}
                className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="Trang trại Mộc Châu"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Địa điểm</label>
              <input
                type="text"
                required
                value={farmLocation}
                onChange={(e) => setFarmLocation(e.target.value)}
                className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="Sơn La"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Tổng diện tích (m²)</label>
              <input
                type="number"
                required
                min={1}
                value={farmArea}
                onChange={(e) => setFarmArea(Number(e.target.value))}
                className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={creatingFarm}
                className="w-full min-h-[44px] bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-bold py-2 rounded-lg transition"
              >
                {creatingFarm ? 'Đang tạo...' : 'Lưu Nông trại'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Danh sách Farms */}
      <div className="space-y-3">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Danh sách Nông trại ({farms.length})
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {farms.map((f) => {
            const isSelected = f.id === activeFarmId;
            return (
              <div
                key={f.id}
                role="button"
                tabIndex={0}
                onClick={() => setActiveFarmId(f.id)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    setActiveFarmId(f.id);
                  }
                }}
                className={`cursor-pointer text-left bg-slate-900 rounded-2xl p-5 transition border ${
                  isSelected
                    ? 'border-2 border-emerald-500/50 shadow-sm'
                    : 'border-slate-800 hover:border-slate-700'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="text-xs font-mono text-emerald-400 font-bold">Farm #{f.id}</span>
                    {isSelected && (
                      <span className="text-[11px] px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 font-semibold">
                        Đang chọn
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-1 shrink-0" onClick={(e) => e.stopPropagation()}>
                    <Tooltip title="Sửa nông trại" description="Cập nhật tên, địa điểm hoặc tổng diện tích nông trại." placement="top">
                      <button
                        type="button"
                        onClick={() => openEditFarm(f)}
                        aria-label={`Sửa nông trại ${f.name}`}
                        className="min-h-[34px] min-w-[34px] inline-flex items-center justify-center rounded-lg text-slate-400 hover:text-emerald-400 hover:bg-slate-800 transition"
                      >
                        <Pencil className="w-3.5 h-3.5" />
                      </button>
                    </Tooltip>
                    <Tooltip title="Xóa nông trại" description="Ngừng hoạt động nông trại (chặn nếu vẫn còn phân khu đang hoạt động)." placement="top">
                      <button
                        type="button"
                        onClick={() => handleDeleteFarm(f)}
                        aria-label={`Xóa nông trại ${f.name}`}
                        className="min-h-[34px] min-w-[34px] inline-flex items-center justify-center rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </Tooltip>
                  </div>
                </div>
                <h3 className="text-base font-bold text-slate-100 mt-2">{f.name}</h3>
                <div className="mt-2 flex items-center gap-1.5 text-xs text-slate-400">
                  <MapPin className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                  <span className="truncate">{f.location}</span>
                </div>
                <div className="mt-1 text-xs text-slate-400">
                  Diện tích: <strong className="text-slate-200 font-mono">{f.total_area} m²</strong>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Form thêm zone */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2 mb-4">
          <Plus className="w-4 h-4 text-emerald-400" />
          <span>
            Thêm Phân khu vào {activeFarm ? activeFarm.name : `Farm #${activeFarmId}`}
          </span>
        </h3>

        <form onSubmit={handleCreateZone} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Tên Phân khu (Zone)</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              placeholder="Khu E - Cà rốt"
            />
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Cây trồng chuyên canh</label>
            <input
              type="text"
              required
              value={cropType}
              onChange={(e) => setCropType(e.target.value)}
              className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              placeholder="Cà rốt F1"
            />
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Diện tích (m²)</label>
            <input
              type="number"
              required
              min={1}
              value={areaM2}
              onChange={(e) => setAreaM2(Number(e.target.value))}
              className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
            />
          </div>
          <div>
            <label className="block text-[11px] text-slate-400 mb-1">Mô tả đặc điểm</label>
            <input
              type="text"
              value={desc}
              onChange={(e) => setDesc(e.target.value)}
              className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
              placeholder="Đất thịt nhẹ..."
            />
          </div>
          <div className="flex items-end">
            <button
              type="submit"
              disabled={loading}
              className="w-full min-h-[44px] bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-bold py-2 rounded-lg transition"
            >
              {loading ? 'Đang tạo...' : 'Tạo Phân khu'}
            </button>
          </div>
        </form>
      </div>

      {/* Grid danh sách các Zone */}
      <div className="space-y-3">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Phân khu thuộc: {activeFarm ? activeFarm.name : `Farm #${activeFarmId}`} ({zones.length})
        </div>
        {zones.length === 0 ? (
          <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-center text-xs text-slate-400">
            Nông trại này chưa có phân khu nào. Tạo phân khu mới ở biểu mẫu bên trên.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {zones.map((z) => (
              <div
                key={z.id}
                className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-sm flex flex-col justify-between gap-4"
              >
                <div>
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-2 min-w-0">
                      <span className="text-xs font-mono text-emerald-400 font-bold">Zone #{z.id}</span>
                      <span className="text-[11px] px-2 py-0.5 bg-slate-800 rounded text-slate-400 font-mono">
                        {z.device_count || 0} Thiết bị
                      </span>
                    </div>
                    <div className="flex items-center gap-1 shrink-0">
                      <Tooltip title="Sửa phân khu" description="Cập nhật tên, cây trồng, diện tích hoặc mô tả của phân khu." placement="top">
                        <button
                          type="button"
                          onClick={() => openEditZone(z)}
                          aria-label={`Sửa phân khu ${z.name}`}
                          className="min-h-[34px] min-w-[34px] inline-flex items-center justify-center rounded-lg text-slate-400 hover:text-emerald-400 hover:bg-slate-800 transition"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                      </Tooltip>
                      <Tooltip title="Xóa phân khu" description="Ngừng hoạt động phân khu (chặn nếu còn thiết bị hoặc lịch trình đang hoạt động)." placement="top">
                        <button
                          type="button"
                          onClick={() => handleDeleteZone(z)}
                          aria-label={`Xóa phân khu ${z.name}`}
                          className="min-h-[34px] min-w-[34px] inline-flex items-center justify-center rounded-lg text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 transition"
                        >
                          <Trash2 className="w-3.5 h-3.5" />
                        </button>
                      </Tooltip>
                    </div>
                  </div>
                  <h3 className="text-base font-bold text-slate-100 mt-2">{z.name}</h3>
                  <div className="mt-3 space-y-1.5 text-xs text-slate-400">
                    <div>
                      Cây trồng: <strong className="text-slate-200">{z.crop_type}</strong>
                    </div>
                    <div>
                      Diện tích: <strong className="text-slate-200 font-mono">{z.area_m2} m²</strong>
                    </div>
                    {z.description && <div className="text-[11px] text-slate-500">{z.description}</div>}
                  </div>
                </div>

                <div className="grid grid-cols-2 gap-2 pt-3 border-t border-slate-800">
                  <Tooltip
                    title="Mở Giám sát Phân khu"
                    description="Chuyển tới màn Tổng quan để xem số liệu cảm biến và biểu đồ của phân khu này."
                    className="w-full"
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setActiveZoneId(z.id);
                        setActiveScreen('SCR-02');
                      }}
                      className="w-full min-h-[40px] inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition"
                    >
                      <Activity className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Giám sát</span>
                    </button>
                  </Tooltip>

                  <Tooltip
                    title="Quản lý Thiết bị Phân khu"
                    description="Mở Danh mục Thiết bị đã lọc theo phân khu này để xem trạng thái hoặc gán cảm biến, máy bơm."
                    className="w-full"
                  >
                    <button
                      type="button"
                      onClick={() => {
                        setActiveZoneId(z.id);
                        setActiveScreen('SCR-10');
                      }}
                      className="w-full min-h-[40px] inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-slate-200 transition"
                    >
                      <Cpu className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Thiết bị</span>
                    </button>
                  </Tooltip>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Modal sửa Nông trại */}
      {editingFarm && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="edit-farm-modal-title"
          onClick={() => setEditingFarm(null)}
        >
          <form
            onSubmit={handleSaveFarm}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 id="edit-farm-modal-title" className="text-sm font-bold text-slate-100">
                Sửa nông trại #{editingFarm.id}
              </h3>
              <Tooltip title="Đóng hộp thoại" description="Hủy thay đổi nông trại và đóng cửa sổ." placement="left">
                <button
                  type="button"
                  onClick={() => setEditingFarm(null)}
                  aria-label="Đóng hộp thoại sửa nông trại"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition"
                >
                  <X className="w-4 h-4" />
                </button>
              </Tooltip>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Tên nông trại</label>
                <input
                  type="text"
                  required
                  value={editFarmName}
                  onChange={(e) => setEditFarmName(e.target.value)}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Địa điểm</label>
                <input
                  type="text"
                  required
                  value={editFarmLocation}
                  onChange={(e) => setEditFarmLocation(e.target.value)}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Tổng diện tích (m²)</label>
                <input
                  type="number"
                  required
                  min={1}
                  value={editFarmArea}
                  onChange={(e) => setEditFarmArea(Number(e.target.value))}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingFarm(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 transition"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={savingFarm}
                className="px-4 py-2 rounded-lg text-xs font-bold text-white bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 transition"
              >
                {savingFarm ? 'Đang lưu...' : 'Lưu thay đổi'}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Modal sửa Phân khu */}
      {editingZone && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="edit-zone-modal-title"
          onClick={() => setEditingZone(null)}
        >
          <form
            onSubmit={handleSaveZone}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl space-y-4"
          >
            <div className="flex items-center justify-between">
              <h3 id="edit-zone-modal-title" className="text-sm font-bold text-slate-100">
                Sửa phân khu #{editingZone.id}
              </h3>
              <Tooltip title="Đóng hộp thoại" description="Hủy thay đổi phân khu và đóng cửa sổ." placement="left">
                <button
                  type="button"
                  onClick={() => setEditingZone(null)}
                  aria-label="Đóng hộp thoại sửa phân khu"
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition"
                >
                  <X className="w-4 h-4" />
                </button>
              </Tooltip>
            </div>
            <div className="space-y-3">
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Tên phân khu</label>
                <input
                  type="text"
                  required
                  value={editZoneName}
                  onChange={(e) => setEditZoneName(e.target.value)}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Cây trồng chuyên canh</label>
                <input
                  type="text"
                  required
                  value={editZoneCrop}
                  onChange={(e) => setEditZoneCrop(e.target.value)}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Diện tích (m²)</label>
                <input
                  type="number"
                  required
                  min={1}
                  value={editZoneArea}
                  onChange={(e) => setEditZoneArea(Number(e.target.value))}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Mô tả</label>
                <input
                  type="text"
                  value={editZoneDesc}
                  onChange={(e) => setEditZoneDesc(e.target.value)}
                  className="w-full min-h-[40px] bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingZone(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 transition"
              >
                Hủy
              </button>
              <button
                type="submit"
                disabled={savingZone}
                className="px-4 py-2 rounded-lg text-xs font-bold text-white bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 transition"
              >
                {savingZone ? 'Đang lưu...' : 'Lưu thay đổi'}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
