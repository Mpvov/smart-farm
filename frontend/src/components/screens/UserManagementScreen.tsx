import React, { useEffect, useState } from 'react';
import { apiFetch } from '../../lib/api';
import { Farm, User } from '../../types';
import { Users, UserPlus, MapPin, X } from 'lucide-react';
import { toast } from 'sonner';
import { Select } from '../ui/Select';

export const UserManagementScreen: React.FC = () => {
  const [users, setUsers] = useState<User[]>([]);
  const [farms, setFarms] = useState<Farm[]>([]);
  const [userFarms, setUserFarms] = useState<Record<string, number[]>>({});
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [role, setRole] = useState<'ADMIN' | 'OPERATOR'>('OPERATOR');
  const [assignedFarmIds, setAssignedFarmIds] = useState<number[]>([]);
  const [loading, setLoading] = useState(false);

  const [editingUser, setEditingUser] = useState<User | null>(null);
  const [editingFarmIds, setEditingFarmIds] = useState<number[]>([]);
  const [savingFarms, setSavingFarms] = useState(false);

  const fetchData = async () => {
    try {
      const [usersRes, farmsRes, mappingRes] = await Promise.all([
        apiFetch<{ data: User[] }>('/users'),
        apiFetch<{ data: Farm[] }>('/farms'),
        apiFetch<{ data: Record<string, number[]> }>('/users/farms'),
      ]);
      setUsers(usersRes.data);
      setFarms(farmsRes.data);
      setUserFarms(mappingRes.data || {});
    } catch (err: any) {
      toast.error(err.message || 'Lỗi tải danh sách người dùng');
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const toggleFarmId = (list: number[], id: number) =>
    list.includes(id) ? list.filter((x) => x !== id) : [...list, id];

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      await apiFetch('/users', {
        method: 'POST',
        body: JSON.stringify({
          email,
          full_name: fullName,
          password,
          role,
          assigned_farm_ids: role === 'OPERATOR' ? assignedFarmIds : [],
        }),
      });
      toast.success('Đã tạo người dùng mới thành công');
      setEmail('');
      setFullName('');
      setPassword('');
      setAssignedFarmIds([]);
      fetchData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi tạo tài khoản');
    } finally {
      setLoading(false);
    }
  };

  const openFarmEditor = (target: User) => {
    setEditingUser(target);
    setEditingFarmIds(userFarms[String(target.id)] || []);
  };

  const handleSaveFarms = async () => {
    if (!editingUser) return;
    setSavingFarms(true);
    try {
      await apiFetch(`/users/${editingUser.id}`, {
        method: 'PUT',
        body: JSON.stringify({ assigned_farm_ids: editingFarmIds }),
      });
      toast.success('Đã cập nhật nông trại phân công');
      setEditingUser(null);
      fetchData();
    } catch (err: any) {
      toast.error(err.message || 'Lỗi cập nhật phân công nông trại');
    } finally {
      setSavingFarms(false);
    }
  };

  const farmNameById = new Map(farms.map((f) => [f.id, f.name]));

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2">
          <Users className="w-5 h-5 text-emerald-400" />
          <span>Quản lý Tài khoản & Phân quyền RBAC</span>
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Kiểm soát truy cập phân định 2 nhóm vai trò: Quản trị viên (Admin) và Người vận hành (Operator)
        </p>
      </div>

      {/* Form tạo mới */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-sm">
        <h3 className="text-sm font-bold text-slate-200 flex items-center gap-2 mb-4">
          <UserPlus className="w-4 h-4 text-emerald-400" />
          <span>Thêm Người dùng / Cấp quyền Mới</span>
        </h3>

        <form onSubmit={handleCreateUser} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Họ và Tên</label>
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="Nguyễn Văn A"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="ten@smartfarm.vn"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Mật khẩu</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full bg-slate-800 border border-slate-700 rounded-lg px-3 py-2 text-xs text-slate-200"
                placeholder="••••••••"
              />
            </div>
            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Vai trò (Role)</label>
              <Select<'OPERATOR' | 'ADMIN'>
                value={role}
                onChange={(val) => setRole(val)}
                ariaLabel="Chọn vai trò người dùng"
                buttonClassName="min-h-[38px] rounded-lg text-xs py-1.5"
                options={[
                  { value: 'OPERATOR', label: 'OPERATOR (Vận hành)' },
                  { value: 'ADMIN', label: 'ADMIN (Quản trị viên)' },
                ]}
              />
            </div>
            <div className="flex items-end">
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 text-white text-xs font-bold py-2 rounded-lg transition"
              >
                {loading ? 'Đang tạo...' : 'Tạo Tài khoản'}
              </button>
            </div>
          </div>

          {role === 'OPERATOR' && farms.length > 0 && (
            <div className="pt-2 border-t border-slate-800/80">
              <div className="text-[11px] text-slate-400 mb-2 flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-emerald-400" />
                <span>Nông trại được phân công (Operator chỉ xem/điều khiển các Farm được chọn)</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {farms.map((farm) => {
                  const selected = assignedFarmIds.includes(farm.id);
                  return (
                    <button
                      key={farm.id}
                      type="button"
                      onClick={() => setAssignedFarmIds((prev) => toggleFarmId(prev, farm.id))}
                      aria-pressed={selected}
                      className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition ${
                        selected
                          ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/40'
                          : 'bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700'
                      }`}
                    >
                      {farm.name}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </form>
      </div>

      {/* Danh sách người dùng */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl overflow-x-auto shadow-sm">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400 font-semibold bg-slate-950/40">
              <th className="py-3 px-4">Họ và Tên</th>
              <th className="py-3 px-4">Email</th>
              <th className="py-3 px-4">Vai trò (Role)</th>
              <th className="py-3 px-4">Nông trại được phân công</th>
              <th className="py-3 px-4">Trạng thái</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/60">
            {users.map((u) => {
              const ids = userFarms[String(u.id)] || [];
              return (
                <tr key={u.id} className="hover:bg-slate-800/30">
                  <td className="py-3 px-4 font-semibold text-slate-200">{u.full_name}</td>
                  <td className="py-3 px-4 text-slate-400 font-mono text-[11px]">{u.email}</td>
                  <td className="py-3 px-4">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        u.role === 'ADMIN'
                          ? 'bg-purple-500/10 text-purple-400 border border-purple-500/20'
                          : 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20'
                      }`}
                    >
                      {u.role}
                    </span>
                  </td>
                  <td className="py-3 px-4">
                    {u.role === 'ADMIN' ? (
                      <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-500/10 text-purple-300 border border-purple-500/20">
                        Toàn bộ nông trại
                      </span>
                    ) : (
                      <div className="flex flex-wrap items-center gap-1.5">
                        {ids.length === 0 ? (
                          <span className="text-slate-500 text-[11px]">Chưa gán</span>
                        ) : (
                          ids.map((fid) => (
                            <span
                              key={fid}
                              className="px-2 py-0.5 rounded text-[10px] font-medium bg-slate-800 text-slate-200 border border-slate-700"
                            >
                              {farmNameById.get(fid) || `Farm #${fid}`}
                            </span>
                          ))
                        )}
                        <button
                          type="button"
                          onClick={() => openFarmEditor(u)}
                          className="px-2 py-0.5 rounded text-[10px] font-semibold text-emerald-400 border border-emerald-500/30 hover:bg-emerald-500/10 transition"
                        >
                          Gán Farm
                        </button>
                      </div>
                    )}
                  </td>
                  <td className="py-3 px-4">
                    <span className="text-emerald-400 font-medium text-[11px] flex items-center gap-1.5">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                      Đang hoạt động
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Modal gán Farm cho Operator */}
      {editingUser && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="assign-farm-modal-title"
          onClick={() => setEditingUser(null)}
        >
          <div
            className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-2xl space-y-4"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between">
              <div>
                <h3 id="assign-farm-modal-title" className="text-sm font-bold text-slate-100">
                  Gán nông trại cho Operator
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">{editingUser.full_name} ({editingUser.email})</p>
              </div>
              <button
                type="button"
                onClick={() => setEditingUser(null)}
                aria-label="Đóng hộp thoại gán nông trại"
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-100 hover:bg-slate-800 transition"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2 max-h-60 overflow-y-auto">
              {farms.map((farm) => {
                const selected = editingFarmIds.includes(farm.id);
                return (
                  <button
                    key={farm.id}
                    type="button"
                    onClick={() => setEditingFarmIds((prev) => toggleFarmId(prev, farm.id))}
                    aria-pressed={selected}
                    className={`w-full text-left px-3 py-2.5 rounded-xl border text-xs flex items-center justify-between transition ${
                      selected
                        ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                        : 'bg-slate-800 text-slate-300 border-slate-700 hover:bg-slate-700'
                    }`}
                  >
                    <span className="font-medium truncate">{farm.name}</span>
                    <span className="text-[10px] font-mono ml-2">
                      {selected ? 'Đã gán' : 'Chưa gán'}
                    </span>
                  </button>
                );
              })}
            </div>

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setEditingUser(null)}
                className="px-4 py-2 rounded-lg text-xs font-medium text-slate-300 bg-slate-800 hover:bg-slate-700 transition"
              >
                Hủy
              </button>
              <button
                type="button"
                disabled={savingFarms}
                onClick={handleSaveFarms}
                className="px-4 py-2 rounded-lg text-xs font-bold text-white bg-emerald-600 hover:bg-emerald-500 disabled:opacity-50 transition"
              >
                {savingFarms ? 'Đang lưu...' : 'Lưu phân công'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
