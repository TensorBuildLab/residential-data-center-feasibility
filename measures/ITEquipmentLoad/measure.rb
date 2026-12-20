# frozen_string_literal: true

# ITEquipmentLoad: adds an IT/GPU electric equipment load to a ResStock (OpenStudio-HPXML) model.
#
# Runs as a ModelMeasure AFTER HPXMLtoOpenStudio (buildstockbatch inserts entries of
# workflow_generator.args.measures right after UpgradeCosts), so the OpenStudio model already exists.
#
# Siting:
#   conditioned space -> all heat to the conditioned zone (fraction_lost = 0)
#   garage            -> all heat to the garage zone; if the unit has no garage, see garage_fallback
#   outside           -> equipment placed in the conditioned zone but fraction_lost = 1 (no zone heat gain)
#
# Reporting: the end-use subcategory must start with 'misc plug loads' so ReportSimulationOutput
# books the energy as Plug Loads (otherwise its "end uses do not sum to total" check fails the run).
# To get the IT load as its own column, request the meter
#   "<end_use_subcategory>:InteriorEquipment:Electricity" via simulation_output_report.output_meters.
class ITEquipmentLoad < OpenStudio::Measure::ModelMeasure
  def name
    'IT Equipment Load'
  end

  def description
    'Adds a scheduled IT/GPU electric load with heat gain to conditioned space, garage, or outdoors.'
  end

  def modeler_description
    'Creates an ElectricEquipment object (end-use subcategory starting with "misc plug loads") in the chosen OS-HPXML space.'
  end

  def arguments(model)
    args = OpenStudio::Measure::OSArgumentVector.new

    arg = OpenStudio::Measure::OSArgument.makeDoubleArgument('it_design_power_w', true)
    arg.setDisplayName('IT wall power at full load (W)')
    arg.setDefaultValue(2800.0)
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeChoiceArgument('location', ['conditioned space', 'garage', 'outside'], true)
    arg.setDisplayName('Location of the IT equipment')
    arg.setDefaultValue('conditioned space')
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeChoiceArgument('garage_fallback', ['outside', 'conditioned space', 'skip'], true)
    arg.setDisplayName('If location=garage and the unit has no garage')
    arg.setDefaultValue('outside')
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeDoubleArgument('constant_fraction', true)
    arg.setDisplayName('Constant load fraction (used when schedule_csv_path is empty)')
    arg.setDefaultValue(1.0)
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeStringArgument('schedule_csv_path', false)
    arg.setDisplayName('Absolute path to CSV of hourly fractions (8760 rows, one column, no header)')
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeStringArgument('rejected_schedule_csv_path', false)
    arg.setDisplayName('Optional CSV of hourly fractions of rated power whose heat is rejected outdoors (8760 rows); schedule_csv_path then holds the part whose heat stays in the zone')
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeDoubleArgument('fraction_radiant', true)
    arg.setDisplayName('Radiant fraction of heat gain')
    arg.setDefaultValue(0.1)
    args << arg

    arg = OpenStudio::Measure::OSArgument.makeStringArgument('end_use_subcategory', true)
    arg.setDisplayName('End-use subcategory (must start with "misc plug loads")')
    arg.setDefaultValue('misc plug loads it equipment')
    args << arg

    args
  end

  def find_space(model, name)
    model.getSpaces.find { |s| s.name.to_s.downcase == name } ||
      model.getSpaces.find { |s| s.thermalZone.is_initialized && s.thermalZone.get.name.to_s.downcase == name }
  end

  def run(model, runner, user_arguments)
    super(model, runner, user_arguments)
    return false unless runner.validateUserArguments(arguments(model), user_arguments)

    power = runner.getDoubleArgumentValue('it_design_power_w', user_arguments)
    location = runner.getStringArgumentValue('location', user_arguments)
    fallback = runner.getStringArgumentValue('garage_fallback', user_arguments)
    frac = runner.getDoubleArgumentValue('constant_fraction', user_arguments)
    csv = runner.getOptionalStringArgumentValue('schedule_csv_path', user_arguments)
    csv = csv.is_initialized ? csv.get.strip : ''
    rej = runner.getOptionalStringArgumentValue('rejected_schedule_csv_path', user_arguments)
    rej = rej.is_initialized ? rej.get.strip : ''
    frac_rad = runner.getDoubleArgumentValue('fraction_radiant', user_arguments)
    subcat = runner.getStringArgumentValue('end_use_subcategory', user_arguments)

    if power <= 0
      runner.registerAsNotApplicable('it_design_power_w <= 0; nothing added.')
      return true
    end
    unless subcat.start_with?('misc plug loads')
      runner.registerError('end_use_subcategory must start with "misc plug loads" so ReportSimulationOutput can attribute it.')
      return false
    end

    conditioned = find_space(model, 'conditioned space')
    if conditioned.nil?
      runner.registerError('Could not find the "conditioned space" space in the model.')
      return false
    end

    space = conditioned
    lost = 0.0
    case location
    when 'garage'
      garage = find_space(model, 'garage')
      if garage
        space = garage
      else
        case fallback
        when 'skip'
          runner.registerAsNotApplicable('No garage in this unit; IT load skipped.')
          return true
        when 'outside'
          lost = 1.0
        end
        runner.registerWarning("No garage in this unit; using fallback '#{fallback}'.")
      end
    when 'outside'
      lost = 1.0
    end

    sched = nil
    if csv.empty?
      sched = OpenStudio::Model::ScheduleConstant.new(model)
      sched.setValue(frac)
      sched.setName('IT equipment schedule')
    else
      unless File.exist?(csv)
        runner.registerError("schedule_csv_path not found: #{csv}")
        return false
      end
      ext = OpenStudio::Model::ExternalFile.getExternalFile(model, csv)
      if ext.empty?
        runner.registerError("Could not load external file #{csv}")
        return false
      end
      sched = OpenStudio::Model::ScheduleFile.new(ext.get, 1, 0)
      sched.setName('IT equipment schedule')
    end

    defn = OpenStudio::Model::ElectricEquipmentDefinition.new(model)
    defn.setName('IT equipment definition')
    defn.setDesignLevel(power)
    defn.setFractionLatent(0.0)
    defn.setFractionRadiant(lost > 0 ? 0.0 : frac_rad)
    defn.setFractionLost(lost)

    equip = OpenStudio::Model::ElectricEquipment.new(defn)
    equip.setName(subcat)
    equip.setEndUseSubcategory(subcat)
    equip.setSpace(space)
    equip.setSchedule(sched)

    # Seasonal heat rejection: a second object draws the remaining power with all of its heat lost to outdoors.
    # Same end-use subcategory, so the IT meter reports the server's total electricity.
    unless rej.empty?
      unless File.exist?(rej)
        runner.registerError("rejected_schedule_csv_path not found: #{rej}")
        return false
      end
      ext2 = OpenStudio::Model::ExternalFile.getExternalFile(model, rej)
      if ext2.empty?
        runner.registerError("Could not load external file #{rej}")
        return false
      end
      sched2 = OpenStudio::Model::ScheduleFile.new(ext2.get, 1, 0)
      sched2.setName('IT equipment rejected-heat schedule')
      defn2 = OpenStudio::Model::ElectricEquipmentDefinition.new(model)
      defn2.setName('IT equipment definition rejected heat')
      defn2.setDesignLevel(power)
      defn2.setFractionLatent(0.0)
      defn2.setFractionRadiant(0.0)
      defn2.setFractionLost(1.0)
      equip2 = OpenStudio::Model::ElectricEquipment.new(defn2)
      equip2.setName("#{subcat} rejected heat")
      equip2.setEndUseSubcategory(subcat)
      equip2.setSpace(conditioned)
      equip2.setSchedule(sched2)
      runner.registerInfo("Added rejected-heat part of the IT load (schedule=#{rej}).")
    end

    runner.registerInfo("Added #{power} W IT load in '#{space.name}' (fraction_lost=#{lost}, schedule=#{csv.empty? ? "constant #{frac}" : csv}).")
    runner.registerValue('it_design_power_w', power)
    runner.registerValue('it_space', space.name.to_s)
    runner.registerValue('it_fraction_lost', lost)
    true
  end
end

ITEquipmentLoad.new.registerWithApplication
